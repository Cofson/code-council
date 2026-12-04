import json
from pathlib import Path
from code_council.cli import main
from code_council.history import History

def test_cli_history(tmp_path):
    source = tmp_path / "sample.py"
    source.write_text("print(1)")
    out = tmp_path / "out"
    db = tmp_path / "history.db"
    config = Path(__file__).resolve().parents[1] / "examples" / "agents.mock.toml"
    assert main(["review", str(source), "--config", str(config), "--out", str(out), "--history", str(db)]) == 0
    assert "usage" in json.loads((out / "report.json").read_text())
    assert History(db).summary()["reviews"] == 1
