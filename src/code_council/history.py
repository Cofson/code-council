import sqlite3
import json
from datetime import datetime, timezone

class History:
    """Opt-in local storage of review metadata, without source or findings text."""
    def __init__(self, path):
        self.path = path
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS reviews (id INTEGER PRIMARY KEY, created TEXT, mode TEXT, verdict TEXT, checked INTEGER, counts TEXT)")
    def record(self, report):
        counts = {}
        for review in report.reviews:
            for finding in review.findings:
                counts[finding.severity] = counts.get(finding.severity, 0) + 1
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT INTO reviews(created,mode,verdict,checked,counts) VALUES(?,?,?,?,?)",
                       (datetime.now(timezone.utc).isoformat(), report.mode, report.verdict, int(report.fact_checked), json.dumps(counts)))
    def summary(self):
        with sqlite3.connect(self.path) as db:
            rows = db.execute("SELECT mode,checked,counts FROM reviews").fetchall()
        result = {"reviews": len(rows), "fact_checked": sum(r[1] for r in rows), "findings": {}}
        for _, _, counts in rows:
            for severity, n in json.loads(counts).items():
                result["findings"][severity] = result["findings"].get(severity, 0) + n
        return result
