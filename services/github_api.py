import time
from abc import abstractmethod, ABC
from threading import Semaphore

import requests

from config.git_config import GitHubConfig
from model.PRComment import PRComment
from model.PullRequest import PullRequest
from utils.constants import RETRY_BASE_DELAY, MAX_RETRIES


class IGitHubClient(ABC):
    """Abstract interface for a GitHub API client."""

    @abstractmethod
    def get_all_pull_requests(self) -> list[PullRequest]:
        """Fetch all pull requests from the configured repository."""
        pass

    @abstractmethod
    def get_reviews_for_pr(self, pr_number: int) -> list[PRComment]:
        """Fetch all reviews for a given pull request number."""
        pass


class GitHubClient(IGitHubClient):
    """Concrete GitHub API client with rate-limit handling and pagination support."""

    def __init__(self, config: GitHubConfig, request_semaphore: Semaphore) -> None:
        """Initialize the client with configuration and a concurrency semaphore.

        Args:
            config: GitHub API configuration.
            request_semaphore: Semaphore used to cap concurrent outbound requests.
        """
        self._config = config
        self._semaphore = request_semaphore
        self._session = requests.Session()
        self._session.headers.update({
            "Authorization": f"Bearer {config.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })

    def _request_with_retry(self, url: str, params: dict) -> requests.Response:
        """Perform a GET request with automatic retry on rate-limit responses.

        Retries up to ``MAX_RETRIES`` times using exponential back-off when the
        server responds with HTTP 403 or 429. Hon-ours the ``Retry-After`` header
        when present.

        Args:
            url: The endpoint URL to request.
            params: Query parameters to include in the request.

        Returns:
            requests.Response: The successful HTTP response.

        Raises:
            requests.HTTPError: If the final retry attempt also fails.
        """
        delay = RETRY_BASE_DELAY
        for attempt in range(1, MAX_RETRIES + 1):
            with self._semaphore:
                response = self._session.get(url, params=params)

            if response.status_code not in (403, 429):
                response.raise_for_status()
                return response

            retry_after = response.headers.get("Retry-After")
            wait = float(retry_after) if retry_after else delay
            print(f"\n [WARN]: Rate limited - waiting {wait:.0f}s (attempt {attempt}/{MAX_RETRIES})")
            time.sleep(wait)
            delay *= 2

        with self._semaphore:
            response = self._session.get(url, params=params)
        response.raise_for_status()
        return response

    def _get_paginated(self, url: str, params: dict | None = None) -> list[dict]:
        """Fetch all pages of a paginated GitHub API endpoint.

        Iterates through pages (100 items per page) until an empty response is
        received, collecting all results into a single list.

        Args:
            url: The endpoint URL to paginate through.
            params: Optional base query parameters to include on every request.

        Returns:
            list[dict]: All items collected across all pages.
        """
        results = []
        base_params = dict(params or {})
        base_params["per_page"] = 100
        page = 1
        while True:
            base_params["page"] = page
            response = self._request_with_retry(url, base_params)
            data = response.json()
            if not data:
                break
            results.extend(data)
            page += 1
        return results

    def get_all_pull_requests(self) -> list[PullRequest]:
        """Fetch all pull requests (open and closed) from the repository.

        Returns:
            list[PullRequest]: A list of all pull requests found.
        """
        url = f"{self._config.base_url}/repos/{self._config.repo_path}/pulls"
        raw_prs = self._get_paginated(url, params={"state": "all"})
        return [PullRequest(number=pr["number"], user_login=pr["user"]["login"]) for pr in raw_prs]

    def get_reviews_for_pr(self, pr_number: int) -> list[PRComment]:
        """Fetch all non-empty reviews for a specific pull request.

        Args:
            pr_number: The pull request number to query.

        Returns:
            list[PRComment]: Reviews that contain a body text.
        """
        url = f"{self._config.base_url}/repos/{self._config.repo_path}/pulls/{pr_number}/reviews"
        raw_reviews = self._get_paginated(url)

        comments = []
        for item in raw_reviews:
            body = item.get("body")
            author = item.get("user", {}).get("login", "")
            html_url = item.get("html_url") or item.get("_links", {}).get("html", {}).get("href", "")

            if body:
                comments.append(PRComment(
                    pr_number=pr_number,
                    body=body,
                    html_url=html_url,
                    author=author
                ))
        return comments
