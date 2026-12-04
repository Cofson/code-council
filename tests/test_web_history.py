import json
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from code_council.server import make_handler

def test_history_roundtrip(tmp_path):
    config = Path(__file__).resolve().parents[1] / "examples" / "agents.mock.toml"
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(config, tmp_path / "history.db"))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{server.server_port}"
    try:
        with urllib.request.urlopen(url + "/api/history", timeout=5) as response:
            assert json.load(response)["summary"]["reviews"] == 0
        req = urllib.request.Request(url + "/api/review", data=b'{"code":"print(1)"}', headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req, timeout=5) as response:
            assert response.status == 200
        with urllib.request.urlopen(url + "/api/history", timeout=5) as response:
            assert json.load(response)["summary"]["reviews"] == 1
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
