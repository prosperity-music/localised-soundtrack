#!/usr/bin/env python3
"""Validate changed movies/*.json files in a PR before auto-merge."""

import json
import sys
import urllib.request
from pathlib import Path

TMDB_PREFIXES = ("https://image.tmdb.org/t/p/", "https://media.themoviedb.org/t/p/")
VALID_POS = {"left", "right", "center"}


def check_image_url(url: str, ctx: str) -> None:
    if not url.startswith(TMDB_PREFIXES):
        raise ValueError(f"{ctx}: URL must start with https://image.tmdb.org/t/p/ or https://media.themoviedb.org/t/p/: {url}")
    check_url = url.replace("https://media.themoviedb.org/t/p/", "https://image.tmdb.org/t/p/").replace("/t/p/original/", "/t/p/w185/")
    req = urllib.request.Request(check_url, method="HEAD", headers={"User-Agent": "localised-soundtrack-ci"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        if resp.status != 200:
            raise ValueError(f"{ctx}: HTTP {resp.status} for {url}")
        ctype = resp.headers.get("Content-Type", "")
        if not ctype.startswith("image/"):
            raise ValueError(f"{ctx}: non-image Content-Type '{ctype}' for {url}")


def validate_movie(path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    for key in ("movie", "movie_slug", "music_director", "languages", "songs"):
        if not data.get(key):
            raise ValueError(f"{path.name}: missing required field '{key}'")
    if not isinstance(data["languages"], list) or not isinstance(data["songs"], list):
        raise ValueError(f"{path.name}: 'languages' and 'songs' must be lists")

    urls = []
    art = data.get("artwork") or {}
    if art.get("phone_cover_url"):
        urls.append((art["phone_cover_url"], f"{path.name}.artwork.phone_cover_url"))
    if art.get("tv_wide_url"):
        urls.append((art["tv_wide_url"], f"{path.name}.artwork.tv_wide_url"))
    if art.get("tv_position") and art["tv_position"] not in VALID_POS:
        raise ValueError(f"{path.name}: invalid tv_position '{art['tv_position']}'")
    for lang, u in (art.get("phone_covers_by_lang") or {}).items():
        if u:
            urls.append((u, f"{path.name}.artwork.phone_covers_by_lang.{lang}"))
    for lang, obj in (art.get("tv_wide_by_lang") or {}).items():
        if isinstance(obj, dict) and obj.get("url"):
            urls.append((obj["url"], f"{path.name}.artwork.tv_wide_by_lang.{lang}"))
            if obj.get("position") and obj["position"] not in VALID_POS:
                raise ValueError(f"{path.name}: invalid tv_wide_by_lang.{lang}.position")

    for s in data["songs"]:
        if not s.get("slug") or not s.get("canonical_title") or not isinstance(s.get("versions"), dict):
            raise ValueError(f"{path.name}: invalid song entry")
        if s.get("tv_wide_url"):
            urls.append((s["tv_wide_url"], f"{path.name}.{s['slug']}.tv_wide_url"))
        if s.get("tv_position") and s["tv_position"] not in VALID_POS:
            raise ValueError(f"{path.name}.{s['slug']}: invalid tv_position")
        for lang, v in s["versions"].items():
            if not v.get("title") or not v.get("id"):
                raise ValueError(f"{path.name}.{s['slug']}.{lang}: missing title or id")
            if v.get("cover_url"):
                urls.append((v["cover_url"], f"{path.name}.{s['slug']}.{lang}.cover_url"))
            if v.get("tv_wide_url"):
                urls.append((v["tv_wide_url"], f"{path.name}.{s['slug']}.{lang}.tv_wide_url"))
            if v.get("tv_position") and v.get("tv_position") not in VALID_POS:
                raise ValueError(f"{path.name}.{s['slug']}.{lang}: invalid tv_position")

    seen = set()
    for url, ctx in urls:
        if url in seen:
            continue
        seen.add(url)
        check_image_url(url, ctx)
    print(f"OK: {path.name} ({len(data['songs'])} songs, {len(seen)} unique artwork URLs verified)")


def main() -> None:
    files = [Path(p) for p in sys.argv[1:] if p.strip()]
    if not files:
        raise ValueError("No changed files provided")
    for p in files:
        if len(p.parts) != 2 or p.parts[0] != "movies" or p.suffix != ".json":
            raise ValueError(f"Only movies/*.json edits allowed for auto-merge, got: {p}")
        validate_movie(p)


if __name__ == "__main__":
    main()
