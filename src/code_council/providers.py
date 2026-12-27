"""LLM providers. Plain HTTP via urllib, so the package has no runtime dependencies."""

from __future__ import annotations

import http.client
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from .usage import extract_usage


class ProviderError(RuntimeError):
    pass


@dataclass
class Provider:
    name: str
    model: str
    usage: list = field(default_factory=list, init=False, repr=False)

    def record_usage(self, data):
        self.usage.append(extract_usage(self.name, self.model, data))

    def complete(self, system: str, prompt: str) -> str:  # pragma: no cover - interface
        raise NotImplementedError


# Free tiers can hold a request for minutes when demand is high.
_TIMEOUT = 300
_HINTS = {
    400: "the request or the key was not accepted",
    401: "the key was not accepted",
    403: "the key was not accepted",
    404: "the model name was not found",
    429: "rate limit or quota reached, wait and try again",
    500: "the service had an error, try again later",
    503: "the service is overloaded, try again later",
}


def _post_json(url: str, payload: dict, headers: dict, timeout: int = _TIMEOUT) -> dict:
    where = url.split("?")[0]
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        hint = _HINTS.get(e.code)
        raise ProviderError(f"HTTP {e.code} from {where}" + (f" ({hint})" if hint else "")) from None
    except TimeoutError:
        raise ProviderError(
            f"No answer from {where} within {timeout} seconds. The service may be busy, try again later."
        ) from None
    except (OSError, http.client.HTTPException) as e:  # URLError is an OSError
        if isinstance(getattr(e, "reason", None), TimeoutError):
            raise ProviderError(f"Could not connect to {where} within {timeout} seconds.") from None
        raise ProviderError(f"Could not reach {where}") from None
    except ValueError:
        raise ProviderError(f"Unreadable reply from {where}") from None


def _key(env: str) -> str:
    value = os.environ.get(env)
    if not value:
        raise ProviderError(f"Set {env} to use this provider.")
    return value


class AnthropicProvider(Provider):
    def complete(self, system: str, prompt: str) -> str:
        data = _post_json(
            "https://api.anthropic.com/v1/messages",
            {
                "model": self.model,
                # Current Claude models always think, and thinking counts toward this limit.
                "max_tokens": 16000,
                "system": system,
                "messages": [{"role": "user", "content": prompt}],
            },
            {"x-api-key": _key("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01"},
        )
        self.record_usage(data)
        return "".join(b.get("text", "") for b in data.get("content", []))


class OpenAIProvider(Provider):
    def complete(self, system: str, prompt: str) -> str:
        data = _post_json(
            "https://api.openai.com/v1/chat/completions",
            {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            },
            {"Authorization": f"Bearer {_key('OPENAI_API_KEY')}"},
        )
        self.record_usage(data)
        return data["choices"][0]["message"]["content"]


class GeminiProvider(Provider):
    def complete(self, system: str, prompt: str) -> str:
        # Key goes in a header, not the URL, so it never shows up in error messages or logs.
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{urllib.parse.quote(self.model, safe='-._')}:generateContent"
        )
        data = _post_json(
            url,
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            },
            {"x-goog-api-key": _key("GEMINI_API_KEY")},
        )
        self.record_usage(data)
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts)


class OllamaProvider(Provider):
    """Local models through Ollama (https://ollama.com). Free, no API key, code stays on your machine.

    Set OLLAMA_HOST to use a server other than http://localhost:11434.
    """

    def complete(self, system: str, prompt: str) -> str:
        host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
        if not host.startswith("http"):
            host = "http://" + host
        data = _post_json(
            f"{host}/api/chat",
            {
                "model": self.model,
                "stream": False,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                "options": {"num_ctx": 16384},
            },
            {},
            timeout=600,
        )
        self.record_usage(data)
        return data.get("message", {}).get("content", "")


class MockProvider(Provider):
    """Offline provider for demos and tests. Deterministic, no network.

    Reviewers return one finding that points at the first non-empty line.
    In diff mode they also label the change. The judge returns a short report.
    """

    def complete(self, system: str, prompt: str) -> str:
        if "You are the fact-checker" in system:
            return json.dumps({"remove": []})
        if "You are the judge" in system:
            diff_mode = "<diff>" in prompt
            lines = [
                "## Summary",
                "Mock judge: the reviewers agree on one low-risk item per role.",
                "",
                "## Fix first",
                "1. Handle errors explicitly instead of failing silently.",
            ]
            if diff_mode:
                lines = [
                    "VERDICT: MIXED", "",
                    "## Summary", "Mock judge: placeholder diff report.", "",
                    "## What improved", "- Example improvement.", "",
                    "## Still to fix", "1. Example remaining issue.",
                ]
            return "\n".join(lines)

        name = system.split("You are ", 1)[1].split(",", 1)[0] if "You are " in system else "Reviewer"
        line_no = _first_code_line(prompt)
        finding = {
            "severity": "low",
            "location": f"line {line_no}",
            "issue": f"{name}: example finding from the offline mock provider.",
            "suggestion": "Run with a real provider for actual review comments.",
        }
        if "<diff>" in prompt:
            finding["change"] = "unchanged"
            return json.dumps(
                {"summary": f"{name}: mock diff review.", "verdict": "same", "findings": [finding]}
            )
        return json.dumps({"summary": f"{name}: mock review.", "findings": [finding]})


def _first_code_line(prompt: str) -> int:
    for line in prompt.splitlines():
        head, sep, rest = line.partition("| ")
        if sep and head.strip().isdigit() and rest.strip():
            return int(head.strip())
    return 1


PROVIDERS = {
    "anthropic": AnthropicProvider,
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
    "ollama": OllamaProvider,
    "mock": MockProvider,
}


def make_provider(name: str, model: str) -> Provider:
    try:
        cls = PROVIDERS[name]
    except KeyError:
        raise ProviderError(
            f"Unknown provider '{name}'. Use one of: {', '.join(sorted(PROVIDERS))}."
        ) from None
    return cls(name=name, model=model)


class FallbackProvider(Provider):
    """Try explicitly configured alternatives only; no implicit data sharing."""
    def __init__(self, primary, alternatives):
        super().__init__(primary.name, primary.model)
        self.chain = (primary, *alternatives)

    def complete(self, system, prompt):
        failures = []
        for provider in self.chain:
            try:
                result = provider.complete(system, prompt)
                if not isinstance(result, str) or not result.strip():
                    raise ProviderError("Empty response")
                return result
            except ProviderError as e:
                failures.append(f"{provider.name}/{provider.model}: {e}")
            except (TimeoutError, KeyError, IndexError, ValueError, TypeError):
                failures.append(f"{provider.name}/{provider.model}: reply without an answer")
        raise ProviderError("All configured providers failed. " + "; ".join(failures))


def configured_provider(name, model, alternatives=()):
    primary = make_provider(name, model)
    if not alternatives:
        return primary
    if not isinstance(alternatives, list) or len(alternatives) > 4:
        raise ValueError("fallback must be a list of at most four provider configurations")
    return FallbackProvider(primary, [make_provider(a["provider"], a.get("model", "")) for a in alternatives])
