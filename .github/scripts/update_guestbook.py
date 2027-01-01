"""Safely prepend a new guestbook entry to README.md from env variables."""

from __future__ import annotations

import html
import os
import re
from pathlib import Path

START_MARKER = "<!-- GUESTBOOK:START -->"
END_MARKER = "<!-- GUESTBOOK:END -->"
MAX_ENTRIES = 5
MAX_MESSAGE_LEN = 120
HEADER = "| Visitor | Message |\n| --- | --- |"
USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")


def extract_message(body: str, title: str) -> str:
    """Pull the textarea response from a GitHub Issue Form body."""
    match = re.search(r"###\s+Message\s*\r?\n\s*(.+?)(?=\r?\n###\s|\Z)", body, re.DOTALL)
    raw = match.group(1) if match else (body.strip() or title.removeprefix("Guestbook:").strip())
    # Collapse whitespace and remove control chars
    cleaned = " ".join(raw.split())
    if len(cleaned) > MAX_MESSAGE_LEN:
        cleaned = cleaned[: MAX_MESSAGE_LEN - 1].rstrip() + "…"
    # Prevent HTML injection, broken markdown tables, links, or marker spoofing
    cleaned = cleaned.replace("<!--", "").replace("-->", "")
    cleaned = html.escape(cleaned, quote=True)
    for ch in ("|", "`", "[", "]", "(", ")"):
        cleaned = cleaned.replace(ch, f"&#{ord(ch)};")
    return cleaned


def main() -> None:
    author = os.environ.get("ISSUE_AUTHOR", "").strip()
    if not USERNAME_RE.match(author):
        raise SystemExit(f"Invalid GitHub username: {author!r}")

    message = extract_message(
        os.environ.get("ISSUE_BODY", ""),
        os.environ.get("ISSUE_TITLE", ""),
    )
    if not message:
        raise SystemExit("Empty guestbook message; skipping.")

    readme_path = Path("README.md")
    content = readme_path.read_text(encoding="utf-8")

    start_idx = content.find(START_MARKER)
    end_idx = content.find(END_MARKER)
    if start_idx == -1 or end_idx == -1 or end_idx <= start_idx:
        raise SystemExit("Guestbook markers not found in README.md")

    block = content[start_idx + len(START_MARKER) : end_idx].strip()
    existing_rows = [
        line.strip()
        for line in block.splitlines()
        if line.strip().startswith("| [@")
    ]

    new_row = f"| [@{author}](https://github.com/{author}) | {message} |"
    updated_rows = [new_row, *existing_rows][:MAX_ENTRIES]
    new_block = "\n".join([HEADER, *updated_rows])

    updated = (
        content[: start_idx + len(START_MARKER)]
        + "\n"
        + new_block
        + "\n"
        + content[end_idx:]
    )
    readme_path.write_text(updated, encoding="utf-8")
    print(f"Added guestbook entry for @{author}")


if __name__ == "__main__":
    main()
