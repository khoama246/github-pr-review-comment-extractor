from dataclasses import dataclass


@dataclass(frozen=True)
class PullRequest:
    """Represents a GitHub Pull Request with its basic metadata."""

    number: int
    user_login: str
