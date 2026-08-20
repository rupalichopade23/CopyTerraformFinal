import os
import json

from openai import OpenAI

from github_tools import annotate_patch


OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
    raise ValueError(
        "OPENAI_API_KEY environment variable was not found."
    )


client = OpenAI(
    api_key=OPENAI_API_KEY
)


def build_review_input(files):
    """
    Prepare GitHub PR changes for OpenAI.
    """

    sections = []

    for file in files:

        filename = file.get("filename")
        patch = file.get("patch")

        if not patch:
            continue

        annotated_patch = annotate_patch(
            patch
        )

        if not annotated_patch:
            continue

        section = f"""
========================================
FILE: {filename}
========================================

{annotated_patch}
"""

        sections.append(section)

    return "\n".join(sections)


def review_pull_request(
    pr_details,
    files,
):
    """
    Review a Pull Request and return structured
    inline comments.
    """

    code_changes = build_review_input(
        files
    )

    title = pr_details.get(
        "title",
        "No title",
    )

    description = (
        pr_details.get("body")
        or "No description provided."
    )

    prompt = f"""
You are a senior software engineer performing
a GitHub Pull Request code review.

Review the supplied code changes.

PR TITLE:

{title}


PR DESCRIPTION:

{description}


CODE CHANGES:

{code_changes}


Lines have this format:

RIGHT 42 | code

or:

LEFT 41 | deleted code


IMPORTANT:

You may ONLY comment on RIGHT lines.

The number following RIGHT is the exact GitHub
line number.

Review for:

- bugs
- security vulnerabilities
- incorrect logic
- error handling problems
- reliability problems
- meaningful performance problems
- dangerous configuration changes
- missing validation
- important missing tests

Do NOT:

- invent issues
- report trivial style problems
- complain about formatting
- create unnecessary comments
- use line numbers that were not provided
- comment on LEFT lines


For each real issue return:

- path
- line
- severity
- body


Severity must be:

Critical
High
Medium
Low


Return ONLY valid JSON.

Do not use Markdown code fences.

Use exactly this structure:

{{
    "summary": "Short overall review summary",
    "comments": [
        {{
            "path": "example.py",
            "line": 42,
            "severity": "High",
            "body": "Explain the problem and how to fix it."
        }}
    ]
}}

If there are no meaningful problems:

{{
    "summary": "No significant issues found.",
    "comments": []
}}
"""

    response = client.responses.create(
        model="gpt-5.6",
        input=prompt,
    )

    raw_output = (
        response.output_text.strip()
    )

    # Defensive cleanup in case JSON
    # is surrounded by code fences

    if raw_output.startswith("```json"):
        raw_output = raw_output[7:]

    elif raw_output.startswith("```"):
        raw_output = raw_output[3:]

    if raw_output.endswith("```"):
        raw_output = raw_output[:-3]

    raw_output = raw_output.strip()

    return json.loads(raw_output)