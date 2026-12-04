"""Actual reported token usage; missing counts remain unknown."""

import math

def extract_usage(provider, model, data):
    u = data.get("usage") or {}
    if provider == "anthropic":
        a, b = u.get("input_tokens"), u.get("output_tokens")
    elif provider == "openai":
        a, b = u.get("prompt_tokens"), u.get("completion_tokens")
    elif provider == "gemini":
        u = data.get("usageMetadata") or {}
        a, b = u.get("promptTokenCount"), u.get("candidatesTokenCount")
        if b is not None:
            b += u.get("thoughtsTokenCount", 0)
    elif provider == "ollama":
        a, b = data.get("prompt_eval_count"), data.get("eval_count")
    else:
        a = b = None
    return {"provider": provider, "model": data.get("model") or model,
            "input_tokens": a, "output_tokens": b}

def summarize_usage(providers, rates=None):
    rows = []
    seen = set()
    def visit(p):
        if id(p) in seen:
            return
        seen.add(id(p))
        for child in getattr(p, "chain", ()):
            visit(child)
        for entry in p.usage:
            row = dict(entry)
            rate = (rates or {}).get(row["provider"], {}).get(row["model"])
            a, b = row["input_tokens"], row["output_tokens"]
            if rate:
                try:
                    rate = {k: float(rate[k]) for k in ("input", "output")}
                    if any(not math.isfinite(v) or v < 0 for v in rate.values()):
                        rate = None
                except (TypeError, ValueError, KeyError, OverflowError):
                    rate = None
            row["cost_usd"] = ((a * rate["input"] + b * rate["output"]) / 1_000_000
                               if rate and a is not None and b is not None else None)
            rows.append(row)
    for p in providers:
        visit(p)
    return rows
