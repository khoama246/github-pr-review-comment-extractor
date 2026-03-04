from abc import ABC, abstractmethod
from threading import Lock

from model.PRComment import PRComment
from model.PullRequest import PullRequest
from services.github_api import IGitHubClient
from utils.constants import MAX_WORKERS
from concurrent.futures import ThreadPoolExecutor, as_completed


class ICommentFilter(ABC):
    """Abstract interface for a PR comment filter strategy."""

    @abstractmethod
    def matches(self, comment: PRComment) -> bool:
        """Return True if the given comment satisfies the filter criteria."""
        pass


class FailedTestCommentFilter(ICommentFilter):
    """Filters PR review comments that report failed CI test results.

    A comment matches when all the following conditions are true:
    - The comment author matches the configured target author.
    - The comment body contains the failure marker (e.g. ``❌``).
    - The comment body contains all three required keywords.
    """

    def __init__(self, target_author: str, marker: str, kw1: str, kw2: str, kw3: str) -> None:
        """Initialize the filter with author and keyword criteria.

        Args:
            target_author: GitHub login of the bot or user that posts the results.
            marker: Unicode marker character indicating a failure (e.g. ``❌``).
            kw1: First required keyword (e.g. ``"PR Validator"``).
            kw2: Second required keyword (e.g. ``"Result:"``).
            kw3: Third required keyword (e.g. ``"Tests failed"``).
        """
        self._target_author = target_author
        self._marker = marker
        self._kw1 = kw1
        self._kw2 = kw2
        self._kw3 = kw3

    def matches(self, comment: PRComment) -> bool:
        """Check whether a comment represents a failed test report.

        Args:
            comment: The PR review comment to evaluate.

        Returns:
            bool: True if the comment matches all filter criteria.
        """
        return (
                comment.author == self._target_author and
                self._marker in comment.body and
                self._kw1 in comment.body and
                self._kw2 in comment.body and
                self._kw3 in comment.body
        )



class ConcurrentCommentProcessor:
    """Fetches and filters PR review comments concurrently using a thread pool."""

    def __init__(self, client: IGitHubClient, comment_filter: ICommentFilter, max_workers: int = MAX_WORKERS) -> None:
        """Initialize the processor with a client, filter, and worker count.

        Args:
            client: GitHub API client used to retrieve reviews.
            comment_filter: Filter strategy applied to each fetched comment.
            max_workers: Maximum number of concurrent worker threads.
        """
        self._client = client
        self._filter = comment_filter
        self._max_workers = max_workers
        self._lock = Lock()

    def process(self, pull_requests: list[PullRequest]) -> list[tuple[int, PRComment]]:
        """Process a list of pull requests and return all matching comments.

        Fetches reviews for each PR concurrently and applies the comment filter.
        Results are sorted by PR number before being returned.

        Args:
            pull_requests: The list of pull requests to scan.

        Returns:
            list[tuple[int, PRComment]]: Pairs of (pr_number, comment) for every
            comment that passed the filter, sorted ascending by PR number.
        """
        matched = []
        total = len(pull_requests)

        def fetch_and_filter(pr: PullRequest):
            reviews = self._client.get_reviews_for_pr(pr.number)
            return [(pr.number, r) for r in reviews if self._filter.matches(r)]

        with ThreadPoolExecutor(max_workers=self._max_workers) as executor:
            futures = {executor.submit(fetch_and_filter, pr): pr for pr in pull_requests}
            for i, future in enumerate(as_completed(futures), 1):
                pr = futures[future]
                print(f"[INFO]: [{i}/{total}] Processing PR #{pr.number}...", end="\r")
                try:
                    results = future.result()
                    with self._lock:
                        matched.extend(results)
                except Exception as exc:
                    print(f"\n [ERROR]: Error PR #{pr.number}: {exc}")

        print()
        matched.sort(key=lambda x: x[0])
        return matched