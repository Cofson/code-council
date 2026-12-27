import pytest
from code_council.providers import Provider, ProviderError, FallbackProvider

class Broken(Provider):
    def complete(self, system, prompt):
        raise ProviderError("unavailable")

class Working(Provider):
    def complete(self, system, prompt):
        return "ok"

def test_fallback():
    assert FallbackProvider(Broken("a", "a"), [Working("b", "b")]).complete("s", "p") == "ok"

def test_exhausted():
    with pytest.raises(ProviderError, match="a/a: unavailable"):
        FallbackProvider(Broken("a", "a"), []).complete("s", "p")
