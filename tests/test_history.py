from code_council.history import History
from code_council.council import Report, Review, Finding

def test_history(tmp_path):
    h = History(tmp_path / "history.db")
    h.record(Report("review", [Review("a", "", [Finding("high", "line 1", "secret")])], "", fact_checked=True))
    assert h.summary() == {"reviews": 1, "fact_checked": 1, "findings": {"high": 1}}
