from code_council import providers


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
