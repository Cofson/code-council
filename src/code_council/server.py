"""Local web UI: paste code (or two versions) and get the council's report.

Runs on 127.0.0.1 by default. API keys stay in your environment on the
server side; the browser never sees them.
"""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path

from .council import Council, load_council

MAX_BODY = 300_000


def make_handler(config_path: Path, history_path: Path | None = None):
    from .history import History
    history = History(history_path) if history_path else None
    page = resources.files("code_council").joinpath("web/index.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # quieter console
            pass

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, page, "text/html; charset=utf-8")
            elif self.path == "/api/history":
                self._json(200, {"enabled": history is not None, "summary": history.summary() if history else None})
            elif self.path == "/api/config":
                council = load_council(config_path, log=lambda *_: None)
                self._json(200, {
                    "reviewers": [
                        {"name": a.name, "role": a.role, "provider": a.provider.name,
                         "model": a.provider.model}
                        for a in council.reviewers
                    ],
                    "judge": {"provider": council.judge.name, "model": council.judge.model},
                    "verifier": ({"provider": council.verifier.name, "model": council.verifier.model}
                                 if council.verifier else None),
                })
            else:
                self._json(404, {"error": "Not found"})

        def do_POST(self):
            if self.path != "/api/review":
                self._json(404, {"error": "Not found"})
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
                if length <= 0:
                    raise ValueError("Invalid length")
            except ValueError:
                self._json(400, {"error": "Invalid Content-Length."})
                return
            if length > MAX_BODY:
                self._json(413, {"error": "Input too large. Review a smaller part at a time."})
                return
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except (json.JSONDecodeError, UnicodeDecodeError):
                self._json(400, {"error": "Body must be JSON."})
                return
            if not isinstance(body, dict) or body.get("mode", "review") not in ("review", "diff"):
                self._json(400, {"error": "Expected a review or diff JSON object."})
                return
            try:
                council: Council = load_council(config_path, log=lambda *_: None)
                lang = str(body.get("language", ""))
                if body.get("mode") == "diff":
                    report = council.compare(str(body.get("old", "")), str(body.get("new", "")), lang)
                else:
                    report = council.review(str(body.get("code", "")), lang)
            except (ValueError, KeyError) as e:
                self._json(400, {"error": str(e)})
                return
            if history:
                history.record(report)
            data = report.to_dict()
            from .usage import summarize_usage
            data["usage"] = summarize_usage([a.provider for a in council.reviewers] +
                                             [council.judge] + ([council.verifier] if council.verifier else []))
            data["markdown"] = report.to_markdown()
            self._json(200, data)

        def _json(self, code: int, obj: dict) -> None:
            self._send(code, json.dumps(obj).encode("utf-8"), "application/json")

        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

    return Handler


def serve(config_path: Path, host: str = "127.0.0.1", port: int = 8765, history_path: Path | None = None) -> None:
    load_council(config_path, log=lambda *_: None)  # fail fast on a bad config
    httpd = ThreadingHTTPServer((host, port), make_handler(config_path, history_path))
    # Ctrl+C must stop the server at once, even while a slow model call is running.
    httpd.daemon_threads = True
    httpd.block_on_close = False
    print(f"code-council UI: http://{host}:{port}  (Ctrl+C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        httpd.server_close()
        # Reviewer calls run in worker threads that Python would otherwise wait
        # for on exit (a local model can take minutes). Exit right away instead.
        os._exit(0)
    httpd.server_close()
