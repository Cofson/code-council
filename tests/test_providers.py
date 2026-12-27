import http.client
import urllib.error
from pathlib import Path

import pytest

from code_council import providers
from code_council.cli import main
from code_council.council import Agent, Council


def _capture(monkeypatch, reply):
    seen = {}

    def fake(url, body, headers, *args, **kwargs):
        seen.update(url=url, body=body, headers=headers)
        return reply

    monkeypatch.setattr(providers, "_post_json", fake)
    return seen


def test_gemini_key_goes_in_a_header_not_the_url(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "secret-key")
    seen = _capture(monkeypatch, {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]})
    assert providers.make_provider("gemini", "gemini-3.8-flash").complete("s", "p") == "ok"
    assert "secret-key" not in seen["url"]
    assert seen["headers"]["x-goog-api-key"] == "secret-key"


def test_anthropic_skips_thinking_blocks_and_leaves_room_for_the_answer(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    seen = _capture(monkeypatch, {"content": [{"type": "thinking", "thinking": ""},
                                              {"type": "text", "text": "answer"}]})
    assert providers.make_provider("anthropic", "claude-sonnet-5-6").complete("s", "p") == "answer"
    assert seen["body"]["max_tokens"] >= 16000


@pytest.mark.parametrize("error", [
    TimeoutError("The read operation timed out"),
    ConnectionResetError("reset"),
    urllib.error.URLError(TimeoutError("connect")),
    http.client.RemoteDisconnected("closed"),
])
def test_network_failures_become_provider_errors(monkeypatch, error):
    def fail(*args, **kwargs):
        raise error

    monkeypatch.setattr(providers.urllib.request, "urlopen", fail)
    with pytest.raises(providers.ProviderError, match="example.test"):
        providers._post_json("https://example.test/v1", {}, {})


def test_one_reviewer_timing_out_does_not_stop_the_others():
    class Slow(providers.Provider):
        def complete(self, system, prompt):
            raise providers.ProviderError("No answer")

    class NoAnswer(providers.Provider):
        def complete(self, system, prompt):
            return {"candidates": []}["candidates"][0]

    class Works(providers.Provider):
        def complete(self, system, prompt):
            return '{"summary": "fine", "findings": []}'

    council = Council(
        reviewers=[Agent("a", "r", Slow("x", "m")), Agent("b", "r", NoAnswer("x", "m")), Agent("c", "r", Works("x", "m"))],
        judge=Works("x", "m"), log=lambda *_: None,
    )
    reviews = council.review("print(1)").reviews
    assert [bool(r.error) for r in reviews] == [True, True, False]


def test_all_reviewers_failing_is_not_reported_as_done(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    root = Path(__file__).parent.parent / "examples"
    code = main(["review", str(root / "orders_new.py"), "--config", str(root / "agents.gemini-free.toml"),
                 "--out", str(tmp_path)])
    captured = capsys.readouterr()
    assert code == 1
    assert "Done" not in captured.out
    assert "No reviewer finished" in captured.err
