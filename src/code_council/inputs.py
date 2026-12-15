"""Turn CLI paths into review input.

Files are read as given. Folders are walked for supported source files.
With import following, local Python modules and relative JS/TS files that the
reviewed files import are added as read-only context so reviewers can see
definitions that live elsewhere. Context files are labelled and are not
themselves under review.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path

from .js_imports import JS_EXTS, js_imports

EXT_LANG = {
    ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript (React)",
    ".jsx": "JavaScript (React)", ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin",
    ".cs": "C#", ".cpp": "C++", ".cc": "C++", ".c": "C", ".h": "C/C++ header", ".rb": "Ruby",
    ".php": "PHP", ".swift": "Swift", ".sol": "Solidity", ".sql": "SQL", ".sh": "Shell",
}

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "env", "__pycache__",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox", "dist", "build", "target",
    "vendor", ".next", "coverage", "runs",
}


@dataclass
class Inputs:
    files: list[Path] = field(default_factory=list)      # under review
    context: list[Path] = field(default_factory=list)    # imported, read-only
    skipped: list[tuple[Path, str]] = field(default_factory=list)

    def text(self) -> str:
        if len(self.files) == 1 and not self.context:
            return self.files[0].read_text(encoding="utf-8")
        parts = [f"// ===== file: {p} =====\n{p.read_text(encoding='utf-8')}" for p in self.files]
        parts += [
            f"// ===== context (imported by the code above, not under review): {p} =====\n"
            f"{p.read_text(encoding='utf-8')}"
            for p in self.context
        ]
        return "\n".join(parts)


def expand(paths: list[Path]) -> tuple[list[Path], list[tuple[Path, str]]]:
    """Expand folders into supported source files, keep files as given."""
    files: list[Path] = []
    skipped: list[tuple[Path, str]] = []
    for path in paths:
        if path.is_dir():
            for f in sorted(_walk(path)):
                if _is_text(f):
                    files.append(f)
                else:
                    skipped.append((f, "not UTF-8 text"))
        else:
            files.append(path)
    seen: set[Path] = set()
    unique = []
    for f in files:
        key = f.resolve()
        if key not in seen:
            seen.add(key)
            unique.append(f)
    return unique, skipped


def _walk(root: Path):
    for child in root.iterdir():
        if child.is_dir():
            if child.name in SKIP_DIRS or child.name.startswith("."):
                continue
            yield from _walk(child)
        elif child.suffix.lower() in EXT_LANG:
            yield child


def _is_text(path: Path) -> bool:
    try:
        path.read_text(encoding="utf-8")
        return True
    except (UnicodeDecodeError, OSError):
        return False


def python_imports(path: Path, root: Path) -> list[Path]:
    """Local modules under `root` imported by the Python file at `path`."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, OSError):
        return []
    found: list[Path] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found += _resolve(alias.name.split("."), root)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = path.parent
                for _ in range(node.level - 1):
                    base = base.parent
                parts = node.module.split(".") if node.module else []
                found += _resolve_from(base, parts, [a.name for a in node.names])
            elif node.module:
                parts = node.module.split(".")
                for base in _search_bases(root):
                    found += _resolve_from(base, parts, [a.name for a in node.names])
    root_r = root.resolve()
    out, seen = [], set()
    for f in found:
        r = f.resolve()
        if r != path.resolve() and r not in seen and r.is_relative_to(root_r):
            seen.add(r)
            out.append(f)
    return out


def local_imports(path: Path, root: Path) -> list[Path]:
    """Local files imported by `path`, for the languages we can follow."""
    if path.suffix == ".py":
        return python_imports(path, root)
    if path.suffix in JS_EXTS:
        return js_imports(path, root)
    return []


def _search_bases(root: Path) -> list[Path]:
    bases = [root]
    if (root / "src").is_dir():
        bases.append(root / "src")
    return bases


def _module_file(base: Path, parts: list[str]) -> Path | None:
    if not parts:
        init = base / "__init__.py"
        return init if init.is_file() else None
    mod = base.joinpath(*parts)
    if mod.with_suffix(".py").is_file():
        return mod.with_suffix(".py")
    if (mod / "__init__.py").is_file():
        return mod / "__init__.py"
    return None


def _resolve(parts: list[str], root: Path) -> list[Path]:
    for base in _search_bases(root):
        f = _module_file(base, parts)
        if f:
            return [f]
    return []


def _resolve_from(base: Path, parts: list[str], names: list[str]) -> list[Path]:
    out = []
    pkg = _module_file(base, parts)
    if pkg:
        out.append(pkg)
    # `from pkg import submodule` imports a module, not just a name
    for name in names:
        if name != "*":
            sub = _module_file(base, parts + [name])
            if sub and sub != pkg:
                out.append(sub)
    return out


def collect(paths: list[Path], follow_imports: int = 0, root: Path | None = None,
            budget: int | None = None, exclude=None) -> Inputs:
    """Build review input from CLI paths.

    follow_imports: how many levels of local Python and JS/TS imports to add as context.
    root: project root used to resolve absolute imports (default: current dir).
    budget: max characters; context files that would exceed it are skipped.
    exclude: callable(Path) -> bool, e.g. a project policy.
    """
    files, skipped = expand(paths)
    if exclude:
        kept = []
        for f in files:
            if exclude(f):
                skipped.append((f, "excluded by policy"))
            else:
                kept.append(f)
        files = kept
    result = Inputs(files=files, skipped=skipped)
    if not follow_imports or not files:
        return result

    root = root or _default_root(files)
    reviewed = {f.resolve() for f in files}
    size = sum(_size(f) for f in files)
    frontier = files
    seen = set(reviewed)
    for _ in range(follow_imports):
        nxt = []
        for f in frontier:
            for dep in local_imports(f, root):
                r = dep.resolve()
                if r in seen:
                    continue
                seen.add(r)
                if exclude and exclude(dep):
                    result.skipped.append((dep, "excluded by policy"))
                    continue
                n = _size(dep)
                if budget is not None and size + n > budget:
                    result.skipped.append((dep, "context over size limit"))
                    continue
                size += n
                result.context.append(dep)
                nxt.append(dep)
        frontier = nxt
    return result


def _default_root(files: list[Path]) -> Path:
    """Current folder if it contains every reviewed file, else their common parent."""
    cwd = Path.cwd().resolve()
    resolved = [f.resolve() for f in files]
    if all(f.is_relative_to(cwd) for f in resolved):
        return cwd
    common = resolved[0].parent
    for f in resolved[1:]:
        while not f.is_relative_to(common):
            common = common.parent
    return common


def _size(path: Path) -> int:
    try:
        return len(path.read_text(encoding="utf-8")) + 120
    except (UnicodeDecodeError, OSError):
        return 0
