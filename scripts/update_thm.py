#!/usr/bin/env python3
"""Refresh the TryHackMe stats table in the profile README.

Reads public data from the TryHackMe profile API and rewrites the block
between the <!-- THM:START --> and <!-- THM:END --> markers in README.md.
Only the standard library is used, so it runs on a plain GitHub Actions runner.
"""

import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = "AadityaGupta"
README = Path(__file__).resolve().parent.parent / "README.md"
API = f"https://tryhackme.com/api/v2/public-profile?username={USERNAME}"


def fetch_profile() -> dict:
    request = urllib.request.Request(API, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = json.load(response)
    data = payload.get("data")
    if not data:
        # TryHackMe sometimes answers 200 with a bot-challenge body instead of data.
        error = payload.get("error") or {}
        raise urllib.error.URLError(error.get("message") or "no profile data returned")
    return data


def build_table(data: dict) -> str:
    rank = f"**#{data['rank']:,}** · Top {data['topPercentage']}% · Lvl {data['level']}"
    return (
        "| 🏆 Rank | 🚪 Rooms | 🎖 Badges | ⭐ Points | 🔥 Best Streak |\n"
        "| :---: | :---: | :---: | :---: | :---: |\n"
        f"| {rank} | **{data['completedRoomsNumber']:,}** | **{data['badgesNumber']}** "
        f"| **{data['totalPoints']:,}** | **{data['largestStreak']} days** |"
    )


def main() -> None:
    try:
        table = build_table(fetch_profile())
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
        print(f"Skipping update, TryHackMe API unavailable: {exc}")
        return

    text = README.read_text(encoding="utf-8")
    updated, replacements = re.subn(
        r"(<!-- THM:START.*?-->)(.*?)(<!-- THM:END -->)",
        lambda match: f"{match.group(1)}\n\n{table}\n\n{match.group(3)}",
        text,
        flags=re.DOTALL,
    )
    if replacements == 0:
        sys.exit("THM markers not found in README.md")

    if updated == text:
        print("TryHackMe stats already up to date.")
        return

    README.write_text(updated, encoding="utf-8")
    print("TryHackMe stats updated.")


if __name__ == "__main__":
    main()
