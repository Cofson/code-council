"""Conservative patch review helpers. Raw findings are not fact-checked."""
import hashlib
import json
import re
import os
import tempfile
from pathlib import Path
from urllib.parse import quote

def added_lines(patch):
    line = None
    result = set()
    for row in patch.splitlines():
        if row.startswith("@@"):
            m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", row)
            line = int(m[1]) if m else None
        elif line is not None:
            if row.startswith("+"):
                result.add(line)
                line += 1
            elif row.startswith(" "):
                line += 1
    return result

def findings(report, path, patch):
    # Reviewer locations refer to numbered prompt lines, not source lines.
    # Map only explicit line numbers to added patch rows.
    mapping = {}
    line = None
    for i, row in enumerate(patch.splitlines(), 1):
        if row.startswith("@@"):
            m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", row)
            line = int(m[1]) if m else None
        elif line is not None:
            if row.startswith("+"):
                mapping[i] = line
                line += 1
            elif row.startswith(" "):
                line += 1
    seen = set()
    result = []
    for review in report["reviews"]:
        if review.get("error"):
            continue
        for f in review["findings"]:
            m = re.fullmatch(r"line (\d+)", f["location"].strip(), re.I)
            if not m or int(m[1]) not in mapping or f.get("change") == "improved":
                continue
            item = {"path": path, "line": mapping[int(m[1])], "severity": f["severity"],
                    "issue": f["issue"], "suggestion": f.get("suggestion", "")}
            key = hashlib.sha256(json.dumps([path,item["line"],item["issue"]], ensure_ascii=False).encode()).hexdigest()
            if key not in seen:
                seen.add(key)
                result.append({**item, "id": key})
    return result

def sarif(items):
    levels = {"critical":"error","high":"error","medium":"warning","low":"note","info":"note"}
    return {"version":"2.1.0","$schema":"https://json.schemastore.org/sarif-2.1.0.json",
            "runs":[{"tool":{"driver":{"name":"Code Council (unverified reviewer findings)",
            "rules":[{"id":"ai-review","shortDescription":{"text":"Unverified AI suggestion"}}]}},
            "results":[{"ruleId":"ai-review","level":levels.get(f["severity"],"note"),
            "message":{"text":f["issue"]},"locations":[{"physicalLocation":{
            "artifactLocation":{"uri":quote(f["path"],safe="/")},
            "region":{"startLine":f["line"]}}}],"partialFingerprints":{"council/v1":f["id"]}} for f in items]}]}

def cached_review(council, patch, path, config, cache_dir):
    # Include all engine source and configuration in the cache identity.
    digest = hashlib.sha256()
    for p in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(p.name.encode())
        digest.update(p.read_bytes())
    digest.update(config.read_bytes())
    digest.update(json.dumps([path,patch]).encode())
    key = digest.hexdigest()
    target = cache_dir / (key + ".json") if cache_dir else None
    if target and target.exists():
        try:
            cached = json.loads(target.read_text(encoding="utf-8"))
            if (isinstance(cached, dict) and isinstance(cached.get("judge"), str)
                    and isinstance(cached.get("reviews"), list) and cached.get("fact_checked") is True
                    and all(isinstance(r, dict) and isinstance(r.get("findings"), list)
                            and not r.get("error") for r in cached["reviews"])):
                return cached
        except (ValueError,OSError):
            pass
    report = council.review(patch, "Unified diff; locations must refer to numbered patch lines").to_dict()
    if target and report["fact_checked"] and all(not r["error"] for r in report["reviews"]):
        cache_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=cache_dir, delete=False) as f:
            json.dump(report,f)
        os.replace(f.name,target)
    return report
