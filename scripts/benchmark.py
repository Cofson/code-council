"""Run reproducible review cases and report latency and expected issue matches."""
import argparse
import json
import time
from pathlib import Path
from code_council.council import load_council, verifier_candidates

def evaluate(report, expected):
    text = '\n'.join(verifier_candidates(report.judge).values()).lower()
    matched = [term for term in expected if term.lower() in text]
    return {"matched": matched, "expected": len(expected), "recall_proxy": len(matched)/len(expected) if expected else None}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True, type=Path)
    p.add_argument("--cases", required=True, type=Path)
    a = p.parse_args()
    results = []
    for case in json.loads(a.cases.read_text(encoding="utf-8")):
        start = time.monotonic()
        report = load_council(a.config, log=lambda *_: None).review(case["code"], case.get("language", ""))
        results.append({"id": case["id"], "seconds": time.monotonic()-start,
                        "reviewer_errors": sum(bool(r.error) for r in report.reviews),
                        "negative_control": case.get("negative_control", False),
                        "raw_findings": sum(len(r.findings) for r in report.reviews),
                        "fact_checked": report.fact_checked,
                        "judge_report": report.judge,
                        "reviewer_findings": report.to_dict()["reviews"],
                        **evaluate(report, case["expected"])})
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
