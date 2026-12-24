#!/usr/bin/env python3
"""Validate all movies/*.json and build minified db.min.json for instant client sync."""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOVIES_DIR = ROOT / "movies"
OUT_FILE = ROOT / "db.min.json"


def get_added_timestamps() -> dict[str, int]:
    """Return {filename: first_added_unix_ms} from git history (ignores edits)."""
    added: dict[str, int] = {}
    try:
        out = subprocess.check_output(
            ["git", "log", "--diff-filter=A", "--name-only", "--format=TS:%ct", "--", "movies/"],
            cwd=ROOT,
            text=True,
            encoding="utf-8",
        )
    except Exception:
        return added
    cur_ts = 0
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("TS:"):
            cur_ts = int(line[3:]) * 1000
        elif line.startswith("movies/") and line.endswith(".json") and cur_ts:
            name = Path(line).name
            added.setdefault(name, cur_ts)
    return added


def main() -> None:
    added_map = get_added_timestamps()
    movies = []
    for path in sorted(MOVIES_DIR.glob("*.json")):
        with path.open("r", encoding="utf-8-sig") as f:
            data = json.load(f)
        if not data.get("movie_slug") or not isinstance(data.get("songs"), list):
            raise ValueError(f"Invalid movie schema in {path.name}")
        if not data.get("added_at"):
            data["added_at"] = added_map.get(path.name, int(path.stat().st_mtime * 1000))
        movies.append(data)

    bundle = {
        "version": 1,
        "count": len(movies),
        "movies": movies,
    }
    OUT_FILE.write_text(
        json.dumps(bundle, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"Built {OUT_FILE.name}: {len(movies)} movies, {OUT_FILE.stat().st_size} bytes")


if __name__ == "__main__":
    main()
