"""Live smoke test using synthetic source only."""
import argparse
import json
import tomllib
from pathlib import Path
from code_council.council import load_council
from code_council.usage import summarize_usage

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--allow-paid", action="store_true")
    args = parser.parse_args()
    config = tomllib.loads(args.config.read_text(encoding="utf-8"))
    stages = list(config["reviewers"]) + [config["judge"]]
    if config.get("verify", {}).get("enabled", True):
        stages.append({**config["judge"], **config.get("verify", {})})
    if not args.allow_paid and any(
        p.get("provider") != "ollama" or p.get("fallback")
        for p in stages
    ):
        parser.error("Only Ollama without fallback is allowed unless --allow-paid is supplied")
    council = load_council(args.config, log=lambda *_: None)
    report = council.review("def divide(a, b):\n    return a / b\n", "Python")
    rows = summarize_usage([a.provider for a in council.reviewers] + [council.judge] +
                           ([council.verifier] if council.verifier else []))
    failures = sum(bool(r.error) for r in report.reviews)
    ok = not failures and bool(report.judge) and not report.judge.startswith(("All reviewers failed", "The judge failed")) and (not council.verifier or report.fact_checked)
    print(json.dumps({"ok": ok, "reviewer_errors": failures, "fact_checked": report.fact_checked, "usage": rows}, indent=2))
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
