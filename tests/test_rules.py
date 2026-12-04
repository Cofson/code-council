import pytest
from code_council.rules import load_policy, apply_policy
from types import SimpleNamespace

def test_policy(tmp_path):
    p = tmp_path / ".council.toml"
    p.write_text('[review]\nignore=["vendor/*"]\nminimum_severity="high"\ninstructions=["Check auth"]')
    policy = load_policy(p)
    assert policy.excludes("vendor/a.py")
    assert not policy.excludes("src/a.py")
    council = SimpleNamespace(reviewers=[SimpleNamespace(role="Security")])
    apply_policy(council, policy)
    assert "Check auth" in council.reviewers[0].role
    assert council.minimum_severity == "high"

def test_invalid_policy(tmp_path):
    p = tmp_path / ".council.toml"
    p.write_text('[review]\nminimum_severity="urgent"')
    with pytest.raises(ValueError):
        load_policy(p)
