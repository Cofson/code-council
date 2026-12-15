from pathlib import Path

import pytest

from code_council.cli import main
from code_council.inputs import collect
from code_council.js_imports import import_specifiers, js_imports

MOCK = str(Path(__file__).resolve().parent.parent / "examples" / "agents.mock.toml")


def write(root: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        f = root / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)
    return root


def deps(root: Path, name: str) -> list[str]:
    return [d.resolve().relative_to(root.resolve()).as_posix() for d in js_imports(root / name, root)]


@pytest.mark.parametrize("ext", [".js", ".ts", ".tsx", ".mjs", ".cjs"])
def test_import_and_require_in_every_extension(tmp_path, ext):  # REQ-001, REQ-002, REQ-003
    root = write(tmp_path, {
        f"app/main{ext}": "import x from './x'\nconst y = require('../y')\n",
        f"app/x{ext}": "", f"y{ext}": "",
    })
    assert deps(root, f"app/main{ext}") == [f"app/x{ext}", f"y{ext}"]


@pytest.mark.parametrize("code", [  # REQ-001, REQ-002
    "import x from './x'",
    "import x, { a as b } from \"./x\";",
    "import {\n  a, // first\n  b,\n} from './x'",
    "import * as x from './x'",
    "import './x'",
    "import type { T } from './x'",
    "import x = require('./x')",
    "export { a } from './x'",
    "export * from './x'",
    "export * as x from './x'",
    "export type { T } from './x'",
    "const x = await import('./x')",
    "const x = import(/* webpackChunkName: 'x' */ `./x`)",
    "const { a } = require('./x')",
    "module.exports = { ...require('./x') }",
    "const s = `a ${require('./x')} b`",
])
def test_import_forms(code):
    assert import_specifiers(code) == ["./x"]


@pytest.mark.parametrize("code", [  # REQ-011
    "// import x from './x'",
    "/* require('./x') */",
    "/*\n * import x from './x'\n */",
    "const s = \"import x from './x'\"",
    "const s = 'it\\'s require(\"./x\")'",
    "const s = `import x from './x'`",
    "const s = `${a} require('./x')`",
    "const r = /require('.\\/x')/",
    "loader.require('./x')",
    "require('./x' + name)",
    "import(`./${name}`)",
    "export const from = './x'",
])
def test_not_an_import(code):
    assert import_specifiers(code) == []


@pytest.mark.parametrize("before", [  # REQ-011: skipping must not hide later imports
    "const url = 'http://example.com'; ",
    "const r = /[/'\"`]/; ",
    "const half = a / 2; const b = c / 2; ",
    "const s = `${{ a: `${1}` }} // '`; ",
    "const el = <p>Don't</p>\n",
    "#!/usr/bin/env node\n",
])
def test_import_after_tricky_code(before):
    assert import_specifiers(before + "require('./x')") == ["./x"]


def test_resolution_priority(tmp_path):  # REQ-003, REQ-004
    order = ["x.ts", "x.tsx", "x.js", "x.mjs", "x.cjs",
             "x/index.ts", "x/index.tsx", "x/index.js", "x/index.mjs", "x/index.cjs"]
    root = write(tmp_path, {"main.ts": "import './x'", **{n: "" for n in order}})
    for name in order:
        assert deps(root, "main.ts") == [name]
        (root / name).unlink()
    assert deps(root, "main.ts") == []


def test_explicit_extension(tmp_path):  # REQ-003
    root = write(tmp_path, {"main.ts": "import './x.js'", "x.js": "", "x.ts": "", "x.tsx": ""})
    for name in ("x.js", "x.ts", "x.tsx"):
        assert deps(root, "main.ts") == [name]
        (root / name).unlink()


def test_folder_paths(tmp_path):  # REQ-004
    root = write(tmp_path, {
        "lib/index.ts": "", "lib.ts": "", "index.js": "",
        "lib/a.ts": "import '.'\nimport '..'\nimport '../lib/'\nimport '../lib'\n",
    })
    assert deps(root, "lib/a.ts") == ["lib/index.ts", "index.js", "lib.ts"]


def test_other_file_types_are_ignored(tmp_path):  # REQ-003
    root = write(tmp_path, {
        "main.ts": "import './data.json'\nimport './style.css'\nimport './view'\n",
        "data.json": "{}", "style.css": "", "view.jsx": "",
    })
    assert deps(root, "main.ts") == []


def test_stays_inside_root(tmp_path):  # REQ-005
    write(tmp_path, {"outside.js": "", "proj/main.js": "import '../outside'\nimport './link'\n"})
    (tmp_path / "proj" / "link.js").symlink_to(tmp_path / "outside.js")
    assert deps(tmp_path / "proj", "main.js") == []


def test_packages_are_not_followed(tmp_path):  # REQ-006
    root = write(tmp_path, {
        "main.js": "import React from 'react'\nrequire('lodash')\nrequire('./node_modules/lodash')\n",
        "node_modules/react/index.js": "", "node_modules/lodash/index.js": "", "react.js": "",
    })
    assert deps(root, "main.js") == []


def test_depth_cycles_and_duplicates(tmp_path):  # REQ-007
    root = write(tmp_path, {
        "a.ts": "import './b'\nimport './b.js'\nimport './a'\nimport './missing'\n",
        "b.ts": "import './c'\nimport './a'\n", "c.ts": "import './d'\n", "d.ts": "",
    })
    for depth, names in enumerate([[], ["b.ts"], ["b.ts", "c.ts"], ["b.ts", "c.ts", "d.ts"]]):
        res = collect([root / "a.ts"], follow_imports=depth, root=root)
        assert [p.name for p in res.context] == names


def test_budget_and_policy(tmp_path):  # REQ-007
    root = write(tmp_path, {"a.js": "import './b'\n", "b.js": "x" * 500})
    tight = collect([root / "a.js"], follow_imports=1, root=root, budget=300)
    assert tight.context == []
    assert [why for _, why in tight.skipped] == ["context over size limit"]
    policy = collect([root / "a.js"], follow_imports=1, root=root, exclude=lambda p: p.name == "b.js")
    assert policy.context == []
    assert [why for _, why in policy.skipped] == ["excluded by policy"]


def test_folder_review_is_unchanged(tmp_path):  # REQ-008
    root = write(tmp_path, {"a.js": "import './b.mjs'\n", "b.mjs": "", "c.cjs": ""})
    assert [p.name for p in collect([root]).files] == ["a.js"]
    assert collect([root], root=root).context == []
    assert [p.name for p in collect([root], follow_imports=1, root=root).context] == ["b.mjs"]


def test_cli_follows_js_imports(tmp_path, capsys, monkeypatch):
    root = write(tmp_path / "proj", {"src/a.ts": "import { b } from '../lib/b'\n", "lib/b.ts": ""})
    monkeypatch.chdir(root)
    assert main(["review", "src/a.ts", "--follow-imports", "--config", MOCK,
                 "--out", str(tmp_path / "out")]) == 0
    assert "Added 1 imported file(s) as context." in capsys.readouterr().err
