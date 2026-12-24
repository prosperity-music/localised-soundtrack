#!/usr/bin/env python3
"""Validate all movies/*.json and build minified db.min.json for instant client sync."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOVIES_DIR = ROOT / "movies"
OUT_FILE = ROOT / "db.min.json"


def main() -> None:
    movies = []
    for path in sorted(MOVIES_DIR.glob("*.json")):
        with path.open("r", encoding="utf-8-sig") as f:
            data = json.load(f)
        if not data.get("movie_slug") or not isinstance(data.get("songs"), list):
            raise ValueError(f"Invalid movie schema in {path.name}")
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
