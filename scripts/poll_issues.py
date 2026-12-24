#!/usr/bin/env python3
"""Monitor live-poll GitHub Issues and flag/unflag needs-reupdate based on 👍/👎 reactions."""

import json
import os
import urllib.request

from apply_issue_patch import extract_patch

REPO = os.environ["GITHUB_REPOSITORY"]
TOKEN = os.environ["GH_TOKEN"]
FLAG_MIN = 3


def gh_api(path: str, method: str = "GET", payload: dict | list | None = None) -> dict | list:
    url = f"https://api.github.com{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "localised-soundtrack-poll",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def count_unique_votes(num: int) -> tuple[int, int]:
    reactions = gh_api(f"/repos/{REPO}/issues/{num}/reactions?per_page=100")
    plus_users: set[str] = set()
    minus_users: set[str] = set()
    for r in reactions:
        login = (r.get("user") or {}).get("login", "").lower()
        c = r.get("content")
        if not login:
            continue
        if c == "+1":
            plus_users.add(login)
        elif c == "-1":
            minus_users.add(login)
    return len(plus_users - minus_users), len(minus_users - plus_users)


def main() -> None:
    issues = gh_api(f"/repos/{REPO}/issues?state=open&per_page=50")
    for issue in issues:
        num = issue["number"]
        body = issue.get("body") or ""
        try:
            extract_patch(body)
        except Exception:
            continue
        labels = {lbl["name"] for lbl in (issue.get("labels") or [])}
        up, down = count_unique_votes(num)
        print(f"Issue #{num}: 👍 {up}, 👎 {down}, labels={sorted(labels)}")

        if down >= FLAG_MIN and down > up and "needs-reupdate" not in labels:
            gh_api(f"/repos/{REPO}/issues/{num}/labels", method="POST", payload={"labels": ["needs-reupdate"]})
            gh_api(
                f"/repos/{REPO}/issues/{num}/comments",
                method="POST",
                payload={"body": f"Flagged as \`needs-reupdate\` by community poll (👎 {down} vs 👍 {up})."},
            )
        elif "needs-reupdate" in labels and up >= down:
            try:
                gh_api(f"/repos/{REPO}/issues/{num}/labels/needs-reupdate", method="DELETE")
            except Exception:
                pass


if __name__ == "__main__":
    main()
