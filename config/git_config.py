import os
from dataclasses import dataclass


@dataclass(frozen=True)
class GitHubConfig:
    """Holds all configuration values required to interact with the GitHub API."""

    token: str
    repo_owner: str
    repo_name: str

    @property
    def base_url(self) -> str:
        """Returns the GitHub REST API base URL."""
        return "https://api.github.com"

    @property
    def repo_path(self) -> str:
        """Returns the full repository path in ``owner/name`` format."""
        return f"{self.repo_owner}/{self.repo_name}"


def load_config() -> GitHubConfig:
    """Load GitHub configuration from environment variables.

    Reads ``GITHUB_TOKEN``, ``GITHUB_REPO_OWNER``, and ``GITHUB_REPO_NAME``
    from the environment (or a ``.env`` file loaded by ``python-dotenv``).

    Returns:
        GitHubConfig: A populated configuration object.

    Raises:
        EnvironmentError: If any required environment variable is missing.
    """
    token = os.environ.get("GITHUB_TOKEN", "")
    repo_owner = os.environ.get("GITHUB_REPO_OWNER", "")
    repo_name = os.environ.get("GITHUB_REPO_NAME", "")

    missing = [k for k, v in
               {"GITHUB_TOKEN": token, "GITHUB_REPO_OWNER": repo_owner, "GITHUB_REPO_NAME": repo_name}.items() if not v]
    if missing:
        raise EnvironmentError(f"[ERROR]: Missing environment variables: {', '.join(missing)}")

    return GitHubConfig(token=token, repo_owner=repo_owner, repo_name=repo_name)
