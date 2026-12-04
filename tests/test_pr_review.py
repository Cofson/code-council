from pathlib import Path
from code_council import pr_review as pr

def test_selection():
    files = [{"filename": "a.py", "patch": "+x"},
             {"filename": "vendor/b.py", "patch": "+y"},
             {"filename": "image.png", "patch": "+z"}]
    assert pr.select_patches(files) == ["File: a.py\n+x\n"]
    assert pr.select_patches(files, budget=1) == []

def test_fork_skipped(monkeypatch):
    def fail(*args):
        raise AssertionError("unexpected API call")
    monkeypatch.setattr(pr, "api", fail)
    pr.run({"pull_request": {"head": {"repo": {"full_name": "fork/repo"}}}}, "owner/repo", Path("unused"))

def test_mock_review_updates_comment(monkeypatch):
    calls = []
    sha = "a" * 40
    def fake(method, path, body=None):
        calls.append((method, path, body))
        if "/files?" in path:
            return [{"filename": "a.py", "patch": "+print(1)"}]
        if "/comments?" in path:
            return [{"id": 7, "user": {"login": "github-actions[bot]"}, "body": pr.MARKER}]
        if method == "GET":
            return {"head": {"sha": sha}}
        return {}
    monkeypatch.setattr(pr, "api", fake)
    event = {"pull_request": {"number": 1, "head": {"sha": sha, "repo": {"full_name": "owner/repo"}}}}
    pr.run(event, "owner/repo", Path(__file__).resolve().parents[1] / "examples/agents.mock.toml")
    writes = [c for c in calls if c[0] == "PATCH"]
    assert len(writes) == 1
    assert "Fix first" in writes[0][2]["body"]
    assert "Reviewed 1 of 1" in writes[0][2]["body"]
