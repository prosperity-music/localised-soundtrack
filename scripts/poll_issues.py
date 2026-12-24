#!/usr/bin/env python3
"""Check open artwork-update GitHub Issues and auto-accept or reject based on 👍/👎 reactions."""

import json
import os
import subprocess
import urllib.request

from apply_issue_patch import extract_patch

REPO = os.environ["GITHUB_REPOSITORY"]
TOKEN = os.environ["GH_TOKEN"]
ACCEPT_MIN = 3
REJECT_MIN = 3


def gh_api(path: str, method: str = "GET", payload: dict | None = None) -> dict | list:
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


def close_issue(num: int, comment: str) -> None:
    gh_api(f"/repos/{REPO}/issues/{num}/comments", method="POST", payload={"body": comment})
    gh_api(f"/repos/{REPO}/issues/{num}", method="PATCH", payload={"state": "closed"})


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
    # exclude anyone who reacted with both 👍 and 👎 on GitHub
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
        up, down = count_unique_votes(num)
        print(f"Issue #{num}: 👍 {up}, 👎 {down}")

        if up >= ACCEPT_MIN and up > down * 2:
            env = {**os.environ, "ISSUE_BODY": body}
            res = subprocess.run(["python", "scripts/apply_issue_patch.py"], env=env)
            if res.returncode == 0:
                close_issue(num, f"Accepted by community poll (👍 {up} vs 👎 {down}). `db.min.json` will rebuild shortly.")
        elif down >= REJECT_MIN and down >= up:
            close_issue(num, f"Rejected by community poll (👍 {up} vs 👎 {down}) — closed for re-update.")


if __name__ == "__main__":
    main()
