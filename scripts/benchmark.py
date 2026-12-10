"""Run reproducible review cases and report latency and expected issue matches.

Each case lists `expected` issues. An entry may give alternatives separated by
`|` ("xss|cross-site"); it counts as matched if any alternative appears in the
judge's actionable findings. Negative controls expect nothing; for them the
number of actionable findings is reported as `flagged_items` (lower is better).
"""
import argparse
import json
import time
from pathlib import Path
from code_council.council import load_council, verifier_candidates


def evaluate(report, expected):
    items = verifier_candidates(report.judge)
    text = '\n'.join(items.values()).lower()
    matched = [term for term in expected
               if any(alt.strip().lower() in text for alt in term.split("|") if alt.strip())]
    return {"matched": matched, "expected": len(expected), "flagged_items": len(items),
            "recall_proxy": len(matched)/len(expected) if expected else None}


def summarize(results):
    positive = [r for r in results if not r["negative_control"]]
    negative = [r for r in results if r["negative_control"]]
    expected = sum(r["expected"] for r in positive)
    matched = sum(len(r["matched"]) for r in positive)
    by_category = {}
    for r in positive:
        c = by_category.setdefault(r.get("category") or "uncategorised", {"expected": 0, "matched": 0})
        c["expected"] += r["expected"]
        c["matched"] += len(r["matched"])
    return {
        "cases": len(results),
        "expected_issues": expected,
        "matched_issues": matched,
        "recall_proxy": matched / expected if expected else None,
        "missed_cases": [r["id"] for r in positive if len(r["matched"]) < r["expected"]],
        "negative_controls": len(negative),
        "negative_controls_flagged": [r["id"] for r in negative if r["flagged_items"]],
        "reviewer_errors": sum(r["reviewer_errors"] for r in results),
        "seconds": round(sum(r["seconds"] for r in results), 2),
        "by_category": by_category,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", required=True, type=Path)
    p.add_argument("--cases", required=True, type=Path)
    p.add_argument("--only", help="Comma-separated case ids to run")
    p.add_argument("--summary", type=Path, help="Also write aggregate results to this JSON file")
    a = p.parse_args()
    cases = json.loads(a.cases.read_text(encoding="utf-8"))
    if a.only:
        wanted = {x.strip() for x in a.only.split(",")}
        cases = [c for c in cases if c["id"] in wanted]
    results = []
    for case in cases:
        start = time.monotonic()
        report = load_council(a.config, log=lambda *_: None).review(case["code"], case.get("language", ""))
        results.append({"id": case["id"], "category": case.get("category", ""),
                        "language": case.get("language", ""),
                        "seconds": time.monotonic()-start,
                        "reviewer_errors": sum(bool(r.error) for r in report.reviews),
                        "negative_control": case.get("negative_control", False),
                        "raw_findings": sum(len(r.findings) for r in report.reviews),
                        "fact_checked": report.fact_checked,
                        "judge_report": report.judge,
                        "reviewer_findings": report.to_dict()["reviews"],
                        **evaluate(report, case["expected"])})
    print(json.dumps(results, indent=2))
    if a.summary:
        a.summary.write_text(json.dumps(summarize(results), indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
