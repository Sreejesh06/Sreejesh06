"""Sync live public GitHub contribution and repository counts into README.md."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

USERNAME = "Sreejesh06"
README_PATH = Path(__file__).resolve().parent.parent / "README.md"
START_MARKER = "<!-- LIVE-STATS:START -->"
END_MARKER = "<!-- LIVE-STATS:END -->"
USER_AGENT = "Sreejesh06-profile-sync"


def _http_get(url: str, headers: dict[str, str]) -> str:
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read().decode("utf-8")


def fetch_public_repo_count(username: str) -> int:
    """Fetch public repository count from the GitHub REST API."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    payload = json.loads(_http_get(f"https://api.github.com/users/{username}", headers))
    public_repos = int(payload["public_repos"])
    assert public_repos > 0, f"Unexpected public_repos value: {public_repos}"
    return public_repos


def fetch_yearly_contributions(username: str) -> int:
    """Fetch last-year contribution count from GitHub's public calendar HTML."""
    headers = {
        "User-Agent": USER_AGENT,
        "X-Requested-With": "XMLHttpRequest",
    }
    html = _http_get(f"https://github.com/users/{username}/contributions", headers)
    match = re.search(
        r"([\d,]+)\s+contributions\s+in\s+the\s+last\s+year",
        html,
        re.IGNORECASE,
    )
    if not match:
        raise RuntimeError(
            "Could not parse yearly contributions heading from GitHub response."
        )
    contributions = int(match.group(1).replace(",", ""))
    assert contributions > 0, f"Unexpected contributions value: {contributions}"
    return contributions


def update_readme(contributions: int, public_repos: int) -> bool:
    """Update the marker-bounded live stats span inside README.md."""
    content = README_PATH.read_text(encoding="utf-8")
    if START_MARKER not in content or END_MARKER not in content:
        raise RuntimeError(
            f"Missing markers {START_MARKER!r} / {END_MARKER!r} in {README_PATH}."
        )

    replacement = (
        f"{START_MARKER}**{contributions:,}+ GitHub contributions** across "
        f"**{public_repos}+ public repositories**{END_MARKER}"
    )
    pattern = re.compile(
        rf"{re.escape(START_MARKER)}.*?{re.escape(END_MARKER)}",
        flags=re.DOTALL,
    )
    updated, count = pattern.subn(replacement, content, count=1)
    if count != 1:
        raise RuntimeError("Expected to replace exactly one live stats block.")

    if updated == content:
        print(
            f"Fetched {contributions:,} contributions and {public_repos} public repos; "
            "README.md already up to date."
        )
        return False

    README_PATH.write_text(updated, encoding="utf-8")
    print(
        f"Fetched {contributions:,} contributions and {public_repos} public repos; "
        "README.md updated."
    )
    return True


def main() -> None:
    contributions = fetch_yearly_contributions(USERNAME)
    public_repos = fetch_public_repo_count(USERNAME)
    update_readme(contributions, public_repos)


if __name__ == "__main__":
    main()
