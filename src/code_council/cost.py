"""Scenario-based cost estimates, not billing measurements."""
import math
import tomllib

def estimate(config, source, rates, output_tokens=1500):
    if output_tokens <= 0:
        raise ValueError("output_tokens must be positive")
    tokens = math.ceil(len(source.encode("utf-8")) / 3)
    reviewers = config["reviewers"]
    judge = config["judge"]
    verify = config.get("verify", {})
    stages = [(r, tokens + 800) for r in reviewers]
    stages.append((judge, tokens + 800 + len(reviewers) * output_tokens))
    if verify.get("enabled", True):
        stages.append(({**judge, **verify}, tokens + 800 + output_tokens * (len(reviewers) + 1)))
    rows = []
    for agent, input_tokens in stages:
        provider = agent["provider"]
        model = agent.get("model", "")
        rate = rates.get(provider, {}).get(model)
        if provider in {"mock", "ollama"}:
            cost = 0.0
        elif rate is None:
            cost = None
        else:
            values = [float(rate[k]) for k in ("input", "output")]
            if any(not math.isfinite(v) or v < 0 for v in values):
                raise ValueError("Rates must be finite and nonnegative")
            cost = (input_tokens * values[0] + output_tokens * values[1]) / 1_000_000
        rows.append({"provider": provider, "model": model, "input_tokens": input_tokens,
                     "output_tokens": output_tokens, "estimated_usd": cost})
    return {"calls": rows, "estimated_usd": None if any(r["estimated_usd"] is None for r in rows)
            else sum(r["estimated_usd"] for r in rows),
            "note": "Scenario only; excludes retries, caching, reasoning and local compute costs."}

def load_estimate(config_path, rates_path, source, output_tokens):
    with config_path.open("rb") as f:
        config = tomllib.load(f)
    rates = {}
    if rates_path:
        with rates_path.open("rb") as f:
            rates = tomllib.load(f)
    return estimate(config, source, rates, output_tokens)
