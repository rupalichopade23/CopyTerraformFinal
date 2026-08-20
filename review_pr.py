import os

from github_tools import (
    get_pr_details,
    get_pr_files,
    post_inline_review,
)

from reviewer import (
    review_pull_request,
)


def main():

    repository = os.getenv(
        "GITHUB_REPOSITORY"
    )

    pr_number = os.getenv(
        "PR_NUMBER"
    )

    if not repository:
        raise ValueError(
            "GITHUB_REPOSITORY was not provided."
        )

    if not pr_number:
        raise ValueError(
            "PR_NUMBER was not provided."
        )

    owner, repo = repository.split(
        "/",
        1,
    )

    print("=" * 60)
    print("AI INLINE PR REVIEWER")
    print("=" * 60)

    print(
        f"Repository: {owner}/{repo}"
    )

    print(
        f"Pull Request: #{pr_number}"
    )

    # ----------------------------------------
    # Get PR
    # ----------------------------------------

    print()
    print("Fetching Pull Request...")

    pr_details = get_pr_details(
        owner,
        repo,
        pr_number,
    )

    print(
        f"Title: {pr_details['title']}"
    )

    # Current commit of the PR

    commit_id = (
        pr_details["head"]["sha"]
    )

    print(
        f"Commit: {commit_id}"
    )

    # ----------------------------------------
    # Get changed files
    # ----------------------------------------

    print()
    print("Fetching changed files...")

    files = get_pr_files(
        owner,
        repo,
        pr_number,
    )

    print(
        f"Changed files: {len(files)}"
    )

    for file in files:
        print(
            f"- {file['filename']}"
        )

    # ----------------------------------------
    # OpenAI
    # ----------------------------------------

    print()
    print(
        "OpenAI is reviewing the PR..."
    )

    result = review_pull_request(
        pr_details,
        files,
    )

    comments = result.get(
        "comments",
        [],
    )

    summary = result.get(
        "summary",
        "AI review completed.",
    )

    print()
    print(
        f"AI found {len(comments)} issue(s)."
    )

    # ----------------------------------------
    # No issues
    # ----------------------------------------

    if not comments:

        print()
        print(
            "No significant issues found."
        )

        return

    # ----------------------------------------
    # Show findings in Action log
    # ----------------------------------------

    for comment in comments:

        print()
        print(
            f"{comment['severity']} | "
            f"{comment['path']}:"
            f"{comment['line']}"
        )

        print(
            comment["body"]
        )

    # ----------------------------------------
    # Post to GitHub
    # ----------------------------------------

    print()
    print(
        "Posting inline comments..."
    )

    github_result = post_inline_review(
        owner=owner,
        repo=repo,
        pr_number=pr_number,
        commit_id=commit_id,
        comments=comments,
        summary=summary,
    )

    print()
    print(
        "AI review successfully "
        "posted to GitHub!"
    )

    print(
        f"Review ID: "
        f"{github_result.get('id')}"
    )


if __name__ == "__main__":
    main()