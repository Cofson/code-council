import json
import threading
import urllib.request
from pathlib import Path

import pytest

from code_council.cli import main
from code_council.council import (
    Agent,
    Council,
    load_council,
    number_lines,
    parse_review,
    unified_diff,
)
from code_council.providers import Provider, ProviderError, make_provider

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
OLD = (EXAMPLES / "orders_old.py").read_text()
NEW = (EXAMPLES / "orders_new.py").read_text()
QUIET = lambda *_: None  # noqa: E731


def mock_council(n=3):
    p = make_provider("mock", "")
    return Council(reviewers=[Agent(f"Reviewer {i}", "review", p) for i in range(n)], judge=p, log=QUIET)


def test_review_mode_collects_every_reviewer():
    report = mock_council().review(OLD, "Python")
    assert report.mode == "review"
    assert len(report.reviews) == 3
    assert all(r.findings for r in report.reviews)
    assert "Fix first" in report.judge
    assert report.verdict == ""


def test_diff_mode_has_verdict_and_diff():
    report = mock_council().compare(OLD, NEW, "Python")
    assert report.mode == "diff"
    assert report.verdict == "MIXED"
    assert "VERDICT" not in report.judge
    assert "Still to fix" in report.judge and "Fix first" not in report.judge
    assert report.diff.startswith("--- old")
    assert all(r.verdict == "same" for r in report.reviews)
    assert all(f.change for r in report.reviews for f in r.findings)


def test_identical_versions_rejected():
    with pytest.raises(ValueError, match="identical"):
        mock_council().compare(OLD, OLD)


def test_empty_and_oversized_input_rejected():
    with pytest.raises(ValueError, match="No code"):
        mock_council().review("   ")
    with pytest.raises(ValueError, match="limit"):
        mock_council().review("x" * 200_000)


def test_number_lines_and_diff():
    assert number_lines("a\nb").splitlines() == ["1| a", "2| b"]
    d = unified_diff("a\nb\n", "a\nc\n")
    assert "-b" in d and "+c" in d


def test_parse_review_handles_fences_and_sorts_by_severity():
    text = "```json\n" + json.dumps({
        "summary": "ok",
        "findings": [
            {"severity": "low", "location": "line 9", "issue": "minor"},
            {"severity": "CRITICAL", "location": "line 7", "issue": "SQL injection"},
            {"severity": "weird", "location": "-", "issue": "unknown severity"},
        ],
    }) + "\n```"
    r = parse_review("Sec", text)
    assert [f.severity for f in r.findings] == ["critical", "low", "info"]
    assert r.findings[0].issue == "SQL injection"


def test_parse_review_falls_back_to_raw_text():
    r = parse_review("Sec", "I think the code is fine, honestly.")
    assert len(r.findings) == 1
    assert r.findings[0].severity == "info"
    assert "fine" in r.findings[0].issue


class Broken(Provider):
    def complete(self, system, prompt):
        raise ProviderError("boom")


def test_one_failing_reviewer_does_not_sink_the_run():
    ok = make_provider("mock", "")
    council = Council(
        reviewers=[Agent("Good", "r", ok), Agent("Bad", "r", Broken("broken", ""))],
        judge=ok,
        log=QUIET,
    )
    report = council.review(OLD)
    errors = {r.agent: r.error for r in report.reviews}
    assert errors["Bad"] == "boom" and errors["Good"] == ""
    assert "Fix first" in report.judge
    assert "_Error: boom_" in report.to_markdown()


def test_load_config():
    council = load_council(EXAMPLES / "agents.mock.toml", log=QUIET)
    assert [a.name for a in council.reviewers] == ["Correctness", "Security", "Maintainability"]
    real = load_council(EXAMPLES / "agents.toml", log=QUIET)
    assert len(real.reviewers) == 4 and real.max_workers == 4


def test_unknown_provider():
    with pytest.raises(ProviderError):
        make_provider("nope", "x")


def test_missing_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(ProviderError, match="ANTHROPIC_API_KEY"):
        make_provider("anthropic", "m").complete("s", "p")


def test_cli_review_and_diff(tmp_path):
    cfg = str(EXAMPLES / "agents.mock.toml")
    assert main(["review", str(EXAMPLES / "orders_old.py"), "--config", cfg, "--out", str(tmp_path / "r")]) == 0
    assert (tmp_path / "r" / "report.md").read_text().startswith("# Code review")
    assert main(["diff", str(EXAMPLES / "orders_old.py"), str(EXAMPLES / "orders_new.py"),
                 "--config", cfg, "--out", str(tmp_path / "d")]) == 0
    data = json.loads((tmp_path / "d" / "report.json").read_text())
    assert data["mode"] == "diff" and data["verdict"] == "MIXED"


def test_cli_missing_file(tmp_path):
    assert main(["review", str(tmp_path / "nope.py"), "--config", str(EXAMPLES / "agents.mock.toml")]) == 2


def test_web_server_end_to_end():
    from http.server import ThreadingHTTPServer

    from code_council.server import make_handler

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(EXAMPLES / "agents.mock.toml"))
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    try:
        page = urllib.request.urlopen(base + "/").read().decode()
        assert "code-council" in page
        cfg = json.loads(urllib.request.urlopen(base + "/api/config").read())
        assert len(cfg["reviewers"]) == 3

        def post(body):
            req = urllib.request.Request(base + "/api/review", data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
            return json.loads(urllib.request.urlopen(req).read())

        out = post({"mode": "diff", "old": OLD, "new": NEW})
        assert out["verdict"] == "MIXED" and out["markdown"].startswith("# Change review")
        out = post({"mode": "review", "code": OLD})
        assert out["mode"] == "review" and len(out["reviews"]) == 3

        req = urllib.request.Request(base + "/api/review", data=json.dumps({"mode": "review", "code": ""}).encode())
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        assert e.value.code == 400
    finally:
        httpd.shutdown()


def test_ollama_provider_against_fake_server(monkeypatch):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    seen = {}

    class Fake(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.update(body)
            out = json.dumps({"message": {"role": "assistant", "content": '{"summary":"ok","findings":[]}'}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    monkeypatch.setenv("OLLAMA_HOST", f"127.0.0.1:{httpd.server_address[1]}")
    try:
        agent = Agent("Correctness", "bugs", make_provider("ollama", "qwen2.5-coder:7b"))
        r = agent.review_code("print(1)")
        assert r.summary == "ok" and r.findings == [] and not r.error
        assert seen["model"] == "qwen2.5-coder:7b" and seen["stream"] is False
    finally:
        httpd.shutdown()


def test_free_configs_load():
    assert load_council(EXAMPLES / "agents.ollama.toml", log=QUIET).max_workers == 1
    assert load_council(EXAMPLES / "agents.gemini-free.toml", log=QUIET).reviewers[0].provider.name == "gemini"


def test_fact_check_runs_and_keeps_verdict():
    council = load_council(EXAMPLES / "agents.mock.toml", log=QUIET)
    assert council.verifier is not None
    report = council.compare(OLD, NEW)
    assert report.fact_checked and report.verdict == "MIXED"
    assert "Removed by fact-check" not in report.judge
    md = report.to_markdown()
    assert "AI fact-check pass" in md and "raw, before fact-check" in md
    assert "findings and verifier cautions may still be incorrect" in md


def test_fact_check_failure_falls_back_to_judge_report():
    ok = make_provider("mock", "")
    council = Council(reviewers=[Agent("A", "r", ok)], judge=ok,
                      verifier=Broken("broken", ""), log=QUIET)
    report = council.compare(OLD, NEW)
    assert not report.fact_checked and report.verdict == "MIXED"
    assert "Still to fix" in report.judge


class DropsVerdict(Provider):
    def complete(self, system, prompt):
        return "## Summary\nverdict line lost"


def test_fact_check_that_drops_verdict_is_ignored():
    ok = make_provider("mock", "")
    council = Council(reviewers=[Agent("A", "r", ok)], judge=ok,
                      verifier=DropsVerdict("x", ""), log=QUIET)
    report = council.compare(OLD, NEW)
    assert report.verdict == "MIXED" and not report.fact_checked


def test_fact_check_can_be_disabled(tmp_path):
    cfg = tmp_path / "c.toml"
    cfg.write_text('[[reviewers]]\nname="A"\nrole="r"\nprovider="mock"\n[verify]\nenabled=false\n')
    council = load_council(cfg, log=QUIET)
    assert council.verifier is None
    assert not council.review(OLD).fact_checked


def test_verifier_decisions_preserve_verdict_and_summary():
    from code_council.council import verifier_candidates, apply_verifier_decisions
    draft = "VERDICT: MIXED\n## Summary\nKeep this\n## Still to fix\n1. Wrong suggestion\n2. Valid issue"
    candidates = verifier_candidates(draft)
    result = apply_verifier_decisions(draft, candidates, json.dumps({"remove": [4]}))
    assert "VERDICT: MIXED" in result and "Keep this" in result
    assert "Wrong suggestion" in result and "Valid issue" in result
    assert "Verifier cautions" in result
    for invalid in ['{"remove":[0]}', '{"remove":[4,4]}', '{"remove":[true]}', 'not json']:
        with pytest.raises(ValueError):
            apply_verifier_decisions(draft, candidates, invalid)


def test_verifier_collects_multiline_items():
    from code_council.council import verifier_candidates
    assert verifier_candidates("## Fix first\n1. Issue\n   continued explanation") == {1: "1. Issue\n   continued explanation"}


def test_benchmark_excludes_removed_section():
    import runpy
    from types import SimpleNamespace
    evaluate = runpy.run_path(str(EXAMPLES.parent / "scripts" / "benchmark.py"))["evaluate"]
    report = SimpleNamespace(judge="## Summary\nNo issue\n## Removed by fact-check\n- injection")
    assert evaluate(report, ["injection"])["recall_proxy"] == 0


def test_verifier_fenced_json_and_complete_code_block():
    from code_council.council import verifier_candidates, apply_verifier_decisions
    draft = "## Fix first\n1. Wrong\n    \x60\x60\x60python\n    print(1)\n    \x60\x60\x60\n2. Valid\n## Summary\nKeep"
    candidates = verifier_candidates(draft)
    result = apply_verifier_decisions(draft, candidates, "\x60\x60\x60json\n{\"remove\":[1]}\n\x60\x60\x60")
    assert "print(1)" in result and "2. Valid" in result and "Keep" in result


def test_clean_review_does_not_invent_judge_findings():
    from code_council.council import Review
    council = mock_council()
    assert "No findings reported" in council._judge("code", [Review("A", "", [])], False)


def test_benchmark_does_not_count_summary_only():
    import runpy
    from types import SimpleNamespace
    evaluate = runpy.run_path(str(EXAMPLES.parent / "scripts" / "benchmark.py"))["evaluate"]
    report = SimpleNamespace(judge="## Summary\nMutable default\n## Fix first\n1. Unrelated issue")
    assert evaluate(report, ["mutable"])["recall_proxy"] == 0


def test_file_separators_are_not_numbered_and_lines_match_each_file(tmp_path):
    from code_council.cli import _read

    first, second = tmp_path / "a.py", tmp_path / "b.py"
    first.write_text("one = 1\ntwo = 2\n")
    second.write_text("three = 3\n")
    numbered = number_lines(_read([first, second])).splitlines()
    assert numbered[0].startswith("// ===== file: ")
    assert "1| one = 1" in numbered[1]
    assert "1| three = 3" in numbered[numbered.index(f"// ===== file: {second} =====") + 1]


def test_ordinary_comments_are_still_numbered():
    assert number_lines("// ===== helpers =====") == "1| // ===== helpers ====="
