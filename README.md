# GitHub PR Review Comment Extractor

Scans all Pull Request reviews in a GitHub repository and exports comments that report failed CI tests to a formatted `.xlsx` file.

## Requirements

- Python 3.12+

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Create a `.env` file in the project root:
   ```env
   GITHUB_TOKEN=your_token_here
   GITHUB_REPO_OWNER=your_org_or_username
   GITHUB_REPO_NAME=your_repo_name
   ```

## Run

```bash
python main.py
```

Output file will be saved as `failed_test_reviews_YYYYMMDD_HHMMSS.xlsx` in the current directory.

## How It Works

- Fetches all PRs (open + closed) from the configured repository
- Scans each PR's reviews concurrently for comments matching the failed-test pattern
- Exports matching comments (PR number, comment body, link) to Excel