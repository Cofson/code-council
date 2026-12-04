"""Review GitHub PR patches without executing contributor code."""
import argparse
import json
import os
import re
import urllib.request
from pathlib import Path
from .council import load_council

MARKER = "<!-- code-council:pr-review -->"
SUFFIXES = {".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".sol", ".sql", ".sh", ".c", ".cpp", ".rb", ".php"}

def select_patches(files, budget=30000, limit=15):
    selected = []
    for f in files:
        name = f["filename"]
        patch = f.get("patch")
        if Path(name).suffix.lower() not in SUFFIXES or not patch:
            continue
        if set(Path(name).parts) & {"vendor", "node_modules", "dist", "build"}:
            continue
        block = f"File: {name}\n{patch}\n"
        if len(selected) < limit and len(block) <= budget:
            selected.append(block)
            budget -= len(block)
    return selected

def api(method, path, body=None):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                 "Accept": "application/vnd.github+json",
                 "Content-Type": "application/json",
                 "X-GitHub-Api-Version": "2022-11-28"},
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

def pages(path):
    result = []
    for page in range(1, 31):
        batch = api("GET", f"{path}?per_page=100&page={page}")
        result.extend(batch)
        if len(batch) < 100:
            return result
    raise ValueError("Pagination limit reached; review aborted")

def run(event, repo, config, cache_dir=None, sarif_path=None, inline=False):
    pr = event["pull_request"]
    if pr["head"]["repo"]["full_name"] != repo or pr.get("draft"):
        return
    number = int(pr["number"])
    sha = pr["head"]["sha"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Invalid head SHA")
    root = f"/repos/{repo}"
    files = pages(f"{root}/pulls/{number}/files")
    patches = select_patches(files)
    items = []
    if patches:
        council = load_council(config, log=lambda *_: None)
        from .advanced import cached_review, findings
        items, reports = [], []
        for f in files:
            if not select_patches([f]) or select_patches([f])[0] not in patches:
                continue
            report = cached_review(council, f["patch"], f["filename"], config, cache_dir)
            if not report["judge"] or report["judge"].startswith(("All reviewers failed", "The judge failed")):
                raise RuntimeError("Council review failed")
            reports.append(f["filename"] + "\n" + report["judge"])
            items.extend(findings(report, f["filename"], f["patch"]))
        output = "\n\n".join(reports)
    else:
        output = "No supported patches to review."
    # Avoid posting stale results after a new push.
    if api("GET", f"{root}/pulls/{number}")["head"]["sha"] != sha:
        return
    if sarif_path:
        from .advanced import sarif
        sarif_path.write_text(json.dumps(sarif(items), indent=2), encoding="utf-8")
    if inline and items:
        import html
        existing_comments = pages(f"{root}/pulls/{number}/comments")
        existing_ids = {c.get("body", "").split("\n", 1)[0] for c in existing_comments
                        if c.get("user", {}).get("login") == "github-actions[bot]"}
        for f in items[:20]:
            marker = f"<!-- council:{sha}:{f['id']} -->"
            if marker in existing_ids:
                continue
            if api("GET", f"{root}/pulls/{number}")["head"]["sha"] != sha:
                return
            safe_issue = html.escape(f["issue"][:2000]).replace("@", "&#64;")
            api("POST", f"{root}/pulls/{number}/comments", {
                "body": marker + "\nUnverified AI suggestion (raw reviewer):\n<pre>" + safe_issue + "</pre>",
                "commit_id": sha, "path": f["path"], "line": f["line"], "side": "RIGHT"})
    # Render model output as inert text: no mentions, links or remote images.
    import html
    safe = html.escape(output[:14000]).replace("@", "&#64;")
    body = (f"{MARKER}\n## Code Council PR review\n\n"
            f"Commit: `{sha[:12]}` · Reviewed {len(patches)} of {len(files)} files.\n\n"
            "Patch-only AI suggestions; not a merge gate.\n\n"
            f"<pre>{safe}</pre>")
    path = f"{root}/issues/{number}/comments"
    existing = next((c for c in pages(path)
                     if c.get("user", {}).get("login") == "github-actions[bot]"
                     and (c.get("body") or "").startswith(MARKER)), None)
    if api("GET", f"{root}/pulls/{number}")["head"]["sha"] != sha:
        return
    if existing:
        api("PATCH", f"{root}/issues/comments/{existing['id']}", {"body": body})
    else:
        api("POST", path, {"body": body})

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--sarif", type=Path)
    parser.add_argument("--inline", action="store_true")
    args = parser.parse_args()
    repo = os.environ["GITHUB_REPOSITORY"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Invalid repository")
    run(json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text()), repo, args.config, args.cache_dir, args.sarif, args.inline)

if __name__ == "__main__":
    main()
