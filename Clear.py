import json,math,re,unicodedata,logging,time,hashlib
from pathlib import Path

LOG_DIR = Path(__file__).resolve().parent
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=str(LOG_DIR / "clear.jsonl"),
    level=logging.INFO,
    encoding="utf-8",
)
logger = logging.getLogger("clear")

def log_result(ok, code="", msg="", text=""):
    if not isinstance(text, str):
        text = repr(text)
    logger.info(json.dumps({
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "ok": ok,
        "code": code,
        "msg": msg,
        "text_head": text[:30],
        "text_hash": hashlib.sha1(text.encode()).hexdigest()[:8],
    }, ensure_ascii=False))

class SchemaError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code

def clear(text) ->str:
    if not isinstance(text,str):
        raise SchemaError("no_str",f"输入是{type(text).__name__}，不是字符串")from None         #不是字符串直接拒掉
    text = re.sub(r"^```(?:json)?\s*", "", text).strip()
    text = re.sub(r"\s*```$", "", text)
    start = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if not start:
        raise SchemaError("no_end", f"{text[-10:]}可能被截断了") from None      #没有{肯定不是json
    text = text[min(start):]
    text = re.sub(r",(\s*[}\]])$", r"\1", text)
    try:
        obj, end = json.JSONDecoder().raw_decode(text)
    except json.JSONDecodeError as e:
        closer = "}" if text.startswith("{") else "]"
        if text.rfind(closer) == -1:                #没有}，很可能是暴力截断了
            raise SchemaError("no_end", f"{text[-10:]}可能被截断了") from None
        raise SchemaError("json_error", f"错误位置：{e.pos}") from None
    rest = text[end:].strip()
    if rest.startswith(("{","[")):
        raise SchemaError("mult_json","有多个json并列")from None        #救不了，回抛吧
    if not isinstance(obj, dict):
        raise SchemaError("no_dict", f"{str(obj)[:10]}不是字典，是{type(obj).__name__}") from None      #不是字典一样回抛
    TABLE = {"amount":{"amount","money","price"},
             "currency":{"currency","货币","币种"}}             #同义词表，清洗转换
    inform = {}
    for k,v in obj.items():
        mapped = k
        for a,b in TABLE.items():
            if k.lower() in b:
                mapped = a
                break
        if mapped in inform:
            raise SchemaError("dup_key", "存在多个同义键")
        inform[mapped] = v                                   #新建字典转换键名
    NEED = {"invoice_no", "amount", "currency"}
    if set(inform.keys()) != NEED:
        raise SchemaError("key_error", f"格式有误，应包含{NEED}") from None         #多键少键键不一致一律回抛
    amount = inform.get("amount")
    if isinstance(amount,bool):      #不收bool
        raise SchemaError("bad_field", f"金额有误（NaN或无穷大或非正数或布尔值），原始值：{inform.get('amount')}") from None
    try:
            amount = unicodedata.normalize("NFKC",str(amount)).strip()
            amount = re.sub(r"^[¥￥][\s]*","",amount)              #支票只收人民币，如果是其他币种要加入实时汇率机制
            amount = re.sub(r"[\s]*[元块圆整]+$","",amount)             #哪怕随便写个汇率凑数也很麻烦，直接只收人民币先
            amount = float(amount.replace(",",""))
    except (ValueError, TypeError):              #清洗完还不是数字，很可能是1万元这种错误写法
        raise SchemaError("bad_field", f"{inform.get('amount')}不是一个数字") from None
    inform["amount"] = amount
    if not math.isfinite(amount) or amount <= 0         #结合实际情况考虑，不可能是负数
        raise SchemaError("bad_field", f"金额有误（NaN或无穷大或非正数或布尔值），原始值：{inform.get('amount')}") from None
    cur = inform["currency"]
    if not isinstance(cur, str):
        raise SchemaError("bad_field", f"{cur} 不是字符串货币代码")from None     #连字符串都不是，有问题，回抛
    cur = unicodedata.normalize("NFKC", cur).upper().strip()
    if cur in ("RMB","人民币"):
        cur = "CNY"
    inform["currency"] = cur
    if inform["currency"] != "CNY":
        raise SchemaError("bad_field",f'{inform["currency"]}不是人民币')        #清洗完还是无法判定为CNY，回抛
    return inform

if __name__ == "__main__":
    DATAS = [
    '```json\n{"invoice_no": "A001", "amount": "100元", "currency": "ＲＭＢ"}\n```',
    '好的，结果如下：{"invoice_no": "A002", "amount": "100圆整", "currency": "RMB"}',
    '{"invoice_no": "A003", "amount": "100块", "currency": "人民币",}',
    '{"invoice_no": "A004", "amount": NaN, "currency": "CNY"}',
    '{"invoice_no": "A005", "amount": 10',
    '"invoice_no: A006, amount: 10"',
    {"invoice_no": "A007", "amount": 1000, "currency": "CNY"},
    '{"invoice_no": "A008", "amount": 1000, "currency": "CNY"}',
    '{"invoice_no": "A009", "Money": "￥1000", "货币": "rmb"}',
    '{"invoice_no": "A010", "amount": 1000, "货币": "CNY"}{"invoice_no": "A011", "amount": 1000, "货币": "CNY"}',
    '{"invoice_no": "A011", "amount": 1000, "money": 2000, "货币": "CNY"}',
]

    for data in DATAS:
        try:
            result = clear(data)
            print(result)
            log_result(True,"ok",str(result),data)
        except SchemaError as e:
            print(f"[{e.code}],{e}")
            log_result(False, e.code, str(e), data)
        except Exception as e:
            print(f"[崩溃:{type(e).__name__}],{e}")
            log_result(False, f"boom:{type(e).__name__}", str(e), data)
