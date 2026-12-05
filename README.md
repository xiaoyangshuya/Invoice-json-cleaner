# Invoice-json-cleaner
A lightweight Python utility designed to sanitize, normalize, and strictly validate noisy JSON outputs (e.g., from LLMs or OCR pipelines) for invoice data extraction.
## Features

- Noise & Wrapper Stripping: Removes Markdown code fences (` ```json `), conversational prefixes, and trailing commas before parsing.
- Key Normalization: Maps synonymous field names (e.g., Money, price → amount; 货币, 币种 → currency) and detects duplicate/conflicting keys.
- Value Sanitization: Normalizes full-width characters (NFKC), strips currency symbols/units (￥, 元, 块, 圆整), and standardizes currency codes (RMB, 人民币 → CNY).
- Structured Error Handling: Raises `SchemaError` with granular error codes (no_str, no_end, json_error, mult_json, dup_key, key_error, bad_field) for downstream retry or fallback handling.
- Observability: Logs execution status, error codes, and input SHA-1 hashes to `clear.jsonl`.

## Usage

Run the built-in test cases directly with Python 3.

## About This Project

This is my first GitHub repository. It may be basic and unpolished, as it took me 4–5 hours to put together, but as someone who started exploring LLM agents less than a month ago, I'm proud of taking this first step.
