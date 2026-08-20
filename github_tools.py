import os
import re
import requests


GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

if not GITHUB_TOKEN:
    raise ValueError(
        "GITHUB_TOKEN environment variable was not found."
    )


def get_headers():
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def get_pr_details(owner, repo, pr_number):
    """
    Get information about the Pull Request.
    """

    url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repo}/pulls/{pr_number}"
    )

    response = requests.get(
        url,
        headers=get_headers(),
        timeout=30,
    )

    response.raise_for_status()

    return response.json()


def get_pr_files(owner, repo, pr_number):
    """
    Get all files changed by the Pull Request.
    """

    url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repo}/pulls/{pr_number}/files"
    )

    all_files = []
    page = 1

    while True:

        response = requests.get(
            url,
            headers=get_headers(),
            params={
                "per_page": 100,
                "page": page,
            },
            timeout=30,
        )

        response.raise_for_status()

        files = response.json()

        if not files:
            break

        all_files.extend(files)

        if len(files) < 100:
            break

        page += 1

    return all_files


def annotate_patch(patch):
    """
    Add real GitHub line numbers to the PR patch.

    Example:

    RIGHT 10 | def login():
    RIGHT 11 |     token = get_token()
    RIGHT 12 |     authenticate(token)
    """

    if not patch:
        return ""

    output = []

    old_line = None
    new_line = None

    hunk_pattern = re.compile(
        r"@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@"
    )

    for raw_line in patch.splitlines():

        if raw_line.startswith("@@"):

            match = hunk_pattern.search(raw_line)

            if match:
                old_line = int(match.group(1))
                new_line = int(match.group(2))

            output.append(raw_line)
            continue

        if old_line is None or new_line is None:
            continue

        # Added line
        if (
            raw_line.startswith("+")
            and not raw_line.startswith("+++")
        ):

            output.append(
                f"RIGHT {new_line} | {raw_line[1:]}"
            )

            new_line += 1

        # Deleted line
        elif (
            raw_line.startswith("-")
            and not raw_line.startswith("---")
        ):

            output.append(
                f"LEFT {old_line} | {raw_line[1:]}"
            )

            old_line += 1

        # Context line
        elif raw_line.startswith(" "):

            output.append(
                f"RIGHT {new_line} | {raw_line[1:]}"
            )

            old_line += 1
            new_line += 1

        # Ignore "\ No newline at end of file"
        elif raw_line.startswith("\\"):
            continue

    return "\n".join(output)


def post_inline_review(
    owner,
    repo,
    pr_number,
    commit_id,
    comments,
    summary,
):
    """
    Post AI comments directly beside code lines
    in the GitHub Pull Request.
    """

    url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repo}/pulls/{pr_number}/reviews"
    )

    github_comments = []

    for comment in comments:

        github_comments.append(
            {
                "path": comment["path"],
                "line": int(comment["line"]),
                "side": "RIGHT",
                "body": (
                    f"**AI Review — "
                    f"{comment['severity']}**\n\n"
                    f"{comment['body']}"
                ),
            }
        )

    data = {
        "commit_id": commit_id,
        "body": summary,
        "event": "COMMENT",
        "comments": github_comments,
    }

    response = requests.post(
        url,
        headers=get_headers(),
        json=data,
        timeout=30,
    )

    response.raise_for_status()

    return response.json()