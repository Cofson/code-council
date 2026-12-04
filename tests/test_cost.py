from code_council.cost import estimate

def test_estimate():
    agent = {"provider": "openai", "model": "test"}
    config = {"reviewers": [agent], "judge": agent, "verify": {"enabled": False}}
    result = estimate(config, "abc", {"openai": {"test": {"input": 1, "output": 2}}}, 100)
    assert len(result["calls"]) == 2
    assert abs(result["estimated_usd"] - 0.002102) < 1e-9

def test_unknown_and_local():
    agent = {"provider": "mock"}
    config = {"reviewers": [agent], "judge": {"provider": "unknown"}}
    result = estimate(config, "", {})
    assert len(result["calls"]) == 3
    assert result["calls"][0]["estimated_usd"] == 0
    assert result["estimated_usd"] is None
