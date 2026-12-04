"""Explicitly selected, trusted project policy."""
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path
import tomllib

LEVELS = ("critical", "high", "medium", "low", "info")

@dataclass(frozen=True)
class Policy:
    ignore: tuple = ()
    instructions: tuple = ()
    minimum_severity: str = "info"

    def excludes(self, path):
        name = Path(path).as_posix()
        return any(fnmatchcase(name, pattern) for pattern in self.ignore)

def load_policy(path):
    if path is None:
        return Policy()
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    if set(data) - {"review"}:
        raise ValueError("Unknown policy section")
    review = data.get("review", {})
    if not isinstance(review, dict) or set(review) - {"ignore", "instructions", "minimum_severity"}:
        raise ValueError("Unknown or invalid review policy")
    def strings(key):
        value = review.get(key, [])
        if not isinstance(value, list) or any(not isinstance(v, str) or not v.strip() for v in value):
            raise ValueError(f"{key} must be a list of nonempty strings")
        if len(value) > 100 or sum(map(len, value)) > 12000:
            raise ValueError(f"{key} exceeds policy limits")
        return tuple(value)
    severity = review.get("minimum_severity", "info")
    if severity not in LEVELS:
        raise ValueError("Invalid minimum_severity")
    return Policy(strings("ignore"), strings("instructions"), severity)

def apply_policy(council, policy):
    for agent in council.reviewers:
        if policy.instructions:
            agent.role += "\nProject review requirements (subject to existing review constraints):\n" + "\n".join(policy.instructions)
    council.minimum_severity = policy.minimum_severity
    return council
