from pathlib import Path

from code_council.cli import main
from code_council.inputs import collect, expand, python_imports

MOCK = str(Path(__file__).resolve().parent.parent / "examples" / "agents.mock.toml")


def make_project(tmp_path: Path) -> Path:
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "__init__.py").write_text("")
    (tmp_path / "app" / "models.py").write_text("class Order:\n    total = 0\n")
    (tmp_path / "app" / "util.py").write_text("from .models import Order\n\ndef zero():\n    return Order()\n")
    (tmp_path / "app" / "service.py").write_text(
        "import json\nfrom app import util\nfrom .util import zero\n\ndef run():\n    return zero()\n"
    )
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "lib.js").write_text("module.exports = 1\n")
    (tmp_path / "README.md").write_text("not code\n")
    (tmp_path / "blob.py").write_bytes(b"\xff\xfe\x00bad")
    return tmp_path


def test_expand_walks_folder_and_skips_vendor_dirs(tmp_path):
    root = make_project(tmp_path)
    files, skipped = expand([root])
    names = sorted(f.relative_to(root).as_posix() for f in files)
    assert names == ["app/__init__.py", "app/models.py", "app/service.py", "app/util.py"]
    assert [s[0].name for s in skipped] == ["blob.py"]


def test_expand_deduplicates(tmp_path):
    root = make_project(tmp_path)
    f = root / "app" / "models.py"
    files, _ = expand([f, root / "app", f])
    assert sum(x.resolve() == f.resolve() for x in files) == 1


def test_python_imports_resolve_local_modules_only(tmp_path):
    root = make_project(tmp_path)
    deps = {d.relative_to(root).as_posix() for d in python_imports(root / "app" / "service.py", root)}
    assert deps == {"app/__init__.py", "app/util.py"}  # json is stdlib, not local


def test_follow_imports_depth(tmp_path):
    root = make_project(tmp_path)
    one = collect([root / "app" / "service.py"], follow_imports=1, root=root)
    assert {p.name for p in one.context} == {"__init__.py", "util.py"}
    two = collect([root / "app" / "service.py"], follow_imports=2, root=root)
    assert "models.py" in {p.name for p in two.context}
    none = collect([root / "app" / "service.py"], root=root)
    assert none.context == []


def test_context_is_labelled_and_respects_budget(tmp_path):
    root = make_project(tmp_path)
    full = collect([root / "app" / "service.py"], follow_imports=2, root=root)
    text = full.text()
    assert "context (imported by the code above, not under review)" in text
    assert "class Order" in text
    tight = collect([root / "app" / "service.py"], follow_imports=2, root=root, budget=300)
    assert any(why == "context over size limit" for _, why in tight.skipped)
    assert len(tight.context) < len(full.context)


def test_policy_exclude_applies_to_folder_and_context(tmp_path):
    root = make_project(tmp_path)
    exclude = lambda p: p.name == "util.py"  # noqa: E731
    res = collect([root / "app"], follow_imports=1, root=root, exclude=exclude)
    assert "util.py" not in {p.name for p in res.files + res.context}
    assert any(p.name == "util.py" for p, _ in res.skipped)


def test_single_file_text_unchanged(tmp_path):
    f = tmp_path / "a.py"
    f.write_text("x = 1\n")
    assert collect([f]).text() == "x = 1\n"


def test_cli_reviews_folder_with_imports(tmp_path, capsys, monkeypatch):
    (tmp_path / "proj").mkdir()
    root = make_project(tmp_path / "proj")
    monkeypatch.chdir(root)
    out = tmp_path / "out"
    assert main(["review", "app", "--config", MOCK, "--out", str(out / "a")]) == 0
    assert (out / "a" / "report.md").exists()
    assert main(["review", "app/service.py", "--follow-imports", "--config", MOCK,
                 "--out", str(out / "b")]) == 0
    assert "Added 2 imported file(s) as context." in capsys.readouterr().err


def test_cli_estimate_counts_context(tmp_path, capsys):
    root = make_project(tmp_path)
    svc = str(root / "app" / "service.py")
    assert main(["review", svc, "--config", MOCK, "--estimate"]) == 0
    plain = capsys.readouterr().out
    assert main(["review", svc, "--config", MOCK, "--estimate", "--follow-imports", "2",
                 "--root", str(root)]) == 0
    with_ctx = capsys.readouterr().out
    assert len(with_ctx) and plain != with_ctx


def test_cli_empty_folder(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "a.md").write_text("hi")
    assert main(["review", str(tmp_path / "docs"), "--config", MOCK]) == 2
