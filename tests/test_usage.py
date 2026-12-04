from code_council.usage import extract_usage, summarize_usage
from code_council.providers import Provider

def test_usage():
    p = Provider("openai", "test")
    p.record_usage({"usage": {"prompt_tokens": 100, "completion_tokens": 20}})
    rows = summarize_usage([p, p], {"openai": {"test": {"input": 1, "output": 2}}})
    assert len(rows) == 1
    assert rows[0]["cost_usd"] == 0.00014

def test_unknown():
    assert extract_usage("gemini", "test", {})["input_tokens"] is None
