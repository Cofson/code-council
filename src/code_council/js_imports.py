"""Find the local files that a JavaScript or TypeScript file imports.

There is no JS parser in the standard library, so a small tokenizer skips
comments, strings, templates and regex literals, and imports are matched on
what is left. JSX text and unusual regex positions are best effort.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

# Also the order in which './x' is tried: './x.ts' wins over './x.js'.
JS_EXTS = (".ts", ".tsx", ".js", ".mjs", ".cjs")

_TOKEN = re.compile(
    r"""(?P<skip>\s+|//[^\n]*|/\*.*?\*/)
      | (?P<str>'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*")
      | (?P<word>[\w$#]+)
      | (?P<op>\.\.\.|=>|.)""",
    re.VERBOSE | re.DOTALL,
)
_REGEX = re.compile(r"/(?:\\[^\n]|\[(?:\\[^\n]|[^\]\\\n])*\]|[^/\\\[\n])+/\w*")
_TEMPLATE_TEXT = re.compile(r"(?:\\.|\$(?!\{)|[^`\\$])*", re.DOTALL)
# A slash after one of these starts a regex literal, otherwise it divides.
_BEFORE_REGEX = set("(,=:[!&|?{;+-*%~^") | {
    "=>", "return", "typeof", "case", "in", "of", "delete", "void", "throw", "new",
    "else", "do", "await", "yield",
}

Token = tuple[str, str]  # (kind, value), kind is "str", "word" or "op"


def _tokens(src: str) -> list[Token]:
    out: list[Token] = []
    braces: list[int] = []  # open braces inside each enclosing `${ }`
    pos = src.find("\n") if src.startswith("#!") else 0
    if pos < 0:
        return out

    def template(start: int) -> int:
        """Read template text from `start` up to its end or the next `${`."""
        end = _TEMPLATE_TEXT.match(src, start).end()
        if src.startswith("${", end):
            braces.append(0)
            out.append(("op", "${"))
            return end + 2
        out.append(("op", "`"))
        return end + 1

    while pos < len(src):
        if src[pos] == "/" and (not out or (out[-1][0] != "str" and out[-1][1] in _BEFORE_REGEX)):
            m = None if src.startswith(("//", "/*"), pos) else _REGEX.match(src, pos)
            if m:
                out.append(("op", "regex"))
                pos = m.end()
                continue
        m = _TOKEN.match(src, pos)
        kind, value = m.lastgroup, m.group()
        pos = m.end()
        if kind == "skip":
            continue
        if kind == "str":
            out.append(("str", value[1:-1]))
        elif value == "`":
            end = _TEMPLATE_TEXT.match(src, pos).end()
            if src.startswith("`", end):  # no `${ }`: a plain string
                out.append(("str", src[pos:end]))
                pos = end + 1
            else:
                pos = template(pos)
        elif value == "}" and braces and braces[-1] == 0:
            braces.pop()
            pos = template(pos)
        else:
            if braces and value in ("{", "}"):
                braces[-1] += 1 if value == "{" else -1
            out.append((kind, value))
    return out


def import_specifiers(src: str) -> list[str]:
    """Literal paths in `import`, `export ... from`, `import()` and `require()`."""
    tokens = _tokens(src)
    end = ("op", "")
    found = []
    for i, token in enumerate(tokens):
        if token not in (("word", "import"), ("word", "export"), ("word", "require")):
            continue
        if i and tokens[i - 1] == ("op", "."):  # a method such as loader.require()
            continue
        after = tokens[i + 1:i + 4] + [end] * 3
        if token[1] != "export" and after[0] == ("op", "("):
            if after[1][0] == "str" and after[2] in (("op", ")"), ("op", ",")):
                found.append(after[1][1])
        elif token[1] == "import" and after[0][0] == "str":
            found.append(after[0][1])
        elif token[1] == "import" or (token[1] == "export" and _is_reexport(after)):
            spec = _from_clause(tokens, i + 1)
            if spec is not None:
                found.append(spec)
    return found


def _is_reexport(after: list[Token]) -> bool:
    first = after[1] if after[0] == ("word", "type") else after[0]
    return first in (("op", "{"), ("op", "*"))


def _from_clause(tokens: list[Token], start: int) -> str | None:
    """The path after `from`, if only names and braces come before it."""
    for i in range(start, len(tokens) - 1):
        kind, value = tokens[i]
        if (kind, value) == ("word", "from") and tokens[i + 1][0] == "str":
            return tokens[i + 1][1]
        if kind == "op" and value not in ("{", "}", ",", "*"):
            return None
    return None


def js_imports(path: Path, root: Path) -> list[Path]:
    """Local files under `root` imported by the JS/TS file at `path`."""
    try:
        src = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return []
    root_r = root.resolve()
    out, seen = [], {path.resolve()}
    for spec in import_specifiers(src):
        # REQ-006: anything that is not relative is a package or an alias
        if spec not in (".", "..") and not spec.startswith(("./", "../")):
            continue
        f = _resolve(path.parent, spec)
        if f is None:
            continue
        r = f.resolve()
        # REQ-005: stay inside the project; REQ-006: no './node_modules/x' either
        if r in seen or not r.is_relative_to(root_r):
            continue
        if "node_modules" in r.relative_to(root_r).parts or "node_modules" in spec.split("/"):
            continue
        seen.add(r)
        out.append(f)
    return out


def _resolve(base: Path, spec: str) -> Path | None:
    """REQ-003, REQ-004: exact file, then extensions, then the folder's index file."""
    target = os.path.normpath(base / spec)
    candidates = []
    if not spec.endswith("/") and spec.split("/")[-1] not in (".", ".."):
        if _is_file(target):
            return Path(target) if target.endswith(JS_EXTS) else None
        candidates += [target + ext for ext in JS_EXTS]
        if target.endswith(".js"):  # TypeScript ESM: './x.js' is written for x.ts
            candidates += [target[:-3] + ext for ext in (".ts", ".tsx")]
    candidates += [os.path.join(target, "index" + ext) for ext in JS_EXTS]
    return next((Path(c) for c in candidates if _is_file(c)), None)


def _is_file(path: str) -> bool:
    return os.path.isfile(path)  # False, not an error, for names the OS rejects
