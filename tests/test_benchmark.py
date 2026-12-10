import json
import runpy
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
CASES = json.loads((ROOT / "benchmarks" / "cases.json").read_text(encoding="utf-8"))
BENCH = runpy.run_path(str(ROOT / "scripts" / "benchmark.py"))


def test_cases_are_well_formed():
    ids = [c["id"] for c in CASES]
    assert len(ids) == len(set(ids)), "duplicate case ids"
    for c in CASES:
        assert c["code"].strip() and c["language"], c["id"]
        if c.get("negative_control"):
            assert c["expected"] == [], c["id"]
        else:
            assert c["expected"] and all(t.strip() for t in c["expected"]), c["id"]


def test_set_covers_languages_and_controls():
    assert len({c["language"] for c in CASES}) >= 6
    assert sum(bool(c.get("negative_control")) for c in CASES) >= 3


def test_alternatives_match_any():
    report = SimpleNamespace(judge="## Fix first\n1. Untrusted input reaches innerHTML; use textContent")
    result = BENCH["evaluate"](report, ["xss|textcontent"])
    assert result["recall_proxy"] == 1 and result["flagged_items"] == 1


def test_summary_counts_misses_and_flagged_controls():
    rows = [
        {"id": "a", "category": "security", "negative_control": False, "expected": 2,
         "matched": ["x"], "flagged_items": 1, "reviewer_errors": 0, "seconds": 1.0},
        {"id": "b", "category": "", "negative_control": True, "expected": 0,
         "matched": [], "flagged_items": 2, "reviewer_errors": 1, "seconds": 0.5},
    ]
    s = BENCH["summarize"](rows)
    assert s["recall_proxy"] == 0.5 and s["missed_cases"] == ["a"]
    assert s["negative_controls_flagged"] == ["b"] and s["reviewer_errors"] == 1
    assert s["by_category"]["security"] == {"expected": 2, "matched": 1}


def test_mock_run_over_selected_cases(tmp_path):
    summary = tmp_path / "summary.json"
    out = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "benchmark.py"),
         "--config", str(ROOT / "examples" / "agents.mock.toml"),
         "--cases", str(ROOT / "benchmarks" / "cases.json"),
         "--only", "division,clean-js-sum", "--summary", str(summary)],
        capture_output=True, text=True, check=True,
    )
    assert [r["id"] for r in json.loads(out.stdout)] == ["division", "clean-js-sum"]
    assert json.loads(summary.read_text())["cases"] == 2
