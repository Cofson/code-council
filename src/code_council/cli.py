"""Command line entry point.

  code-council review app.py utils.py --config agents.toml
  code-council review src/ --follow-imports --config agents.toml
  code-council diff old.py new.py --config agents.toml
  code-council serve --config agents.toml
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .council import MAX_CHARS, load_council
from .inputs import EXT_LANG, collect
from .providers import ProviderError

def _language(paths: list[Path], override: str | None) -> str:
    if override:
        return override
    langs = {EXT_LANG.get(p.suffix.lower(), "") for p in paths} - {""}
    return ", ".join(sorted(langs))


def _read(paths: list[Path]) -> str:
    if len(paths) == 1:
        return paths[0].read_text(encoding="utf-8")
    # several files: keep file boundaries visible to the reviewers
    return "\n".join(f"// ===== file: {p} =====\n{p.read_text(encoding='utf-8')}" for p in paths)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="code-council",
        description="Multi-agent code review. Several LLM reviewers, one merged report.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    rv = sub.add_parser("review", help="Review code and suggest improvements")
    rv.add_argument("files", type=Path, nargs="+",
                    help="Source files or folders (folders are searched for supported files)")
    rv.add_argument("--follow-imports", type=int, nargs="?", const=1, default=0, metavar="DEPTH",
                    help="Add local Python modules and relative JS/TS files imported by the "
                         "reviewed files as read-only context (default depth 1)")
    rv.add_argument("--root", type=Path,
                    help="Project root for resolving imports (default: current folder)")

    df = sub.add_parser("diff", help="Compare an old and a new version of the code")
    df.add_argument("old", type=Path, help="Old version")
    df.add_argument("new", type=Path, help="New version")

    for p in (rv, df):
        p.add_argument("--config", type=Path, required=True, help="Reviewers config (TOML)")
        p.add_argument("--policy", type=Path, help="Trusted project policy TOML")
        p.add_argument("--lang", help="Language hint, e.g. 'Python' (default: from file extension)")
        p.add_argument("--estimate", action="store_true", help="Estimate cost offline; do not call models")
        p.add_argument("--rates", type=Path, help="TOML prices in USD per million tokens")
        p.add_argument("--output-tokens", type=int, default=1500, help="Assumed output tokens per call")
        p.add_argument("--history", type=Path, help="Opt-in local SQLite history")
        p.add_argument("--out", type=Path, help="Output folder (default: runs/<timestamp>)")

    sv = sub.add_parser("serve", help="Start the local web UI")
    sv.add_argument("--config", type=Path, required=True, help="Reviewers config (TOML)")
    sv.add_argument("--history", type=Path, help="Opt-in local SQLite history")
    sv.add_argument("--host", default="127.0.0.1")
    sv.add_argument("--port", type=int, default=8765)

    args = parser.parse_args(argv)

    if args.command == "serve":
        from .server import serve
        try:
            serve(args.config, args.host, args.port, args.history)
        except (ProviderError, ValueError, KeyError, OSError) as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
        return 0

    inputs = args.files if args.command == "review" else [args.old, args.new]
    from .rules import load_policy, apply_policy
    try:
        policy = load_policy(args.policy)
    except (ValueError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    missing = [p for p in inputs if not p.exists()]
    if missing:
        print(f"File not found: {missing[0]}", file=sys.stderr)
        return 2
    collected = None
    if args.command == "review":
        collected = collect(args.files, follow_imports=args.follow_imports, root=args.root,
                            budget=MAX_CHARS, exclude=policy.excludes)
        for path, why in collected.skipped:
            print(f"Skipped {path}: {why}", file=sys.stderr)
        if collected.context:
            print(f"Added {len(collected.context)} imported file(s) as context.", file=sys.stderr)
        args.files = collected.files
        inputs = args.files
    elif any(policy.excludes(p) for p in inputs):
        print("Diff input excluded by policy.", file=sys.stderr)
        return 2
    if not inputs:
        print("No supported files to review (all excluded or none found).", file=sys.stderr)
        return 2
    code = collected.text() if collected else _read(inputs)

    if args.estimate:
        from .cost import load_estimate
        try:
            result = load_estimate(args.config, args.rates, code, args.output_tokens)
            print(json.dumps(result, indent=2))
        except (ValueError, KeyError, OSError, TypeError) as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
        return 0

    import tomllib
    from .usage import summarize_usage
    try:
        rates = tomllib.loads(args.rates.read_text(encoding="utf-8")) if args.rates else {}
    except (ValueError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    out = args.out or Path("runs") / datetime.now().strftime("%Y%m%d-%H%M%S")
    try:
        council = apply_policy(load_council(args.config), policy)
        lang = _language(inputs, args.lang)
        if args.command == "review":
            report = council.review(code, lang)
        else:
            report = council.compare(
                args.old.read_text(encoding="utf-8"), args.new.read_text(encoding="utf-8"), lang
            )
    except (ProviderError, ValueError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    out.mkdir(parents=True, exist_ok=True)
    (out / "report.md").write_text(report.to_markdown(), encoding="utf-8")
    data = report.to_dict()
    data["usage"] = summarize_usage([a.provider for a in council.reviewers] +
                                    [council.judge] + ([council.verifier] if council.verifier else []), rates)
    (out / "report.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    if args.history:
        from .history import History
        History(args.history).record(report)
    if all(r.error for r in report.reviews):
        print(f"\nNo reviewer finished, so there is no review. Details: {out / 'report.md'}", file=sys.stderr)
        return 1
    if report.verdict:
        print(f"\nVerdict: new version is {report.verdict.lower()}")
    print(f"\nDone. Report: {out / 'report.md'}")
    print("Suggestions only. Nothing was changed in your code.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
