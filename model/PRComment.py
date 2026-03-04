from dataclasses import dataclass


@dataclass(frozen=True)
class PRComment:
    """Represents a review comment left on a Pull Request."""

    pr_number: int
    body: str
    html_url: str
    author: str
