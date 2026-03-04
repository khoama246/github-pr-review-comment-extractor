from datetime import datetime
from threading import Semaphore

from dotenv import load_dotenv

from config.git_config import load_config
from model.ExportRow import ExportRow
from services.comment_processor import ConcurrentCommentProcessor, FailedTestCommentFilter
from services.excel_export import ExcelExporter
from services.github_api import GitHubClient
from utils.constants import MAX_CONCURRENT_REQUESTS, TARGET_COMMENT_AUTHOR, FILTER_MARKER, \
    FILTER_KEYWORD_2, FILTER_KEYWORD_1, FILTER_KEYWORD_3

load_dotenv()

def main():
    """Entry point for the PR failed-test scanner.

    Loads configuration, fetches all pull requests, scans their reviews for
    failed CI comments, and exports the results to a timestamped Excel file.
    """
    try:
        config = load_config()
    except Exception as e:
        print(f"[ERROR]: Configuration error: {e}")
        return

    request_semaphore = Semaphore(MAX_CONCURRENT_REQUESTS)
    client = GitHubClient(config, request_semaphore)
    comment_filter = FailedTestCommentFilter(
        target_author=TARGET_COMMENT_AUTHOR,
        marker=FILTER_MARKER,
        kw1=FILTER_KEYWORD_1,
        kw2=FILTER_KEYWORD_2,
        kw3=FILTER_KEYWORD_3
    )
    processor = ConcurrentCommentProcessor(client, comment_filter)

    print(f"[INFO]: Fetching PRs for {config.repo_path}...")
    prs = client.get_all_pull_requests()
    print(f"[INFO]: Found {len(prs)} PRs. Scanning reviews for failed tests...")

    matched_pairs = processor.process(prs)

    if not matched_pairs:
        print("[WARN]: No matching failed test reviews found.")
        return

    export_rows = [
        ExportRow(no=i, pr_number=p[0], comment=p[1].body, link=p[1].html_url)
        for i, p in enumerate(matched_pairs, 1)
    ]

    output_file = f"failed_test_reviews_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    ExcelExporter().export(export_rows, output_file)
    print(f"[INFO]: Successfully exported {len(export_rows)} items to {output_file}")


if __name__ == "__main__":
    main()
