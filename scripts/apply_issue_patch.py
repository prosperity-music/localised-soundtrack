#!/usr/bin/env python3
"""Apply a pre-filled artwork JSON patch from a GitHub Issue body to movies/<slug>.json."""

import json
import os
import re
import sys
from pathlib import Path

from validate_pr import validate_movie

ROOT = Path(__file__).resolve().parent.parent
MOVIES_DIR = ROOT / "movies"
VALID_POS = {"left", "right", "center"}


def extract_patch(body: str) -> dict:
    m = re.search(r"```json\s*(\{.*?\})\s*```", body, re.DOTALL)
    if not m:
        raise ValueError("No ```json ... ``` patch block found in issue body")
    return json.loads(m.group(1))


def main() -> None:
    body = os.environ.get("ISSUE_BODY", "")
    if not body and len(sys.argv) > 1:
        body = Path(sys.argv[1]).read_text(encoding="utf-8")
    patch = extract_patch(body)

    slug = str(patch.get("movie_slug", "")).strip()
    if not re.fullmatch(r"[a-z0-9_]+", slug):
        raise ValueError(f"Invalid movie_slug: {slug}")
    path = MOVIES_DIR / f"{slug}.json"
    if not path.exists():
        raise ValueError(f"Movie file not found: {path.name}")

    data = json.loads(path.read_text(encoding="utf-8-sig"))
    mode = patch.get("mode")
    lang = str(patch.get("lang") or "").strip()
    phone = str(patch.get("phone") or "").strip()
    wide = str(patch.get("wide") or "").strip()
    pos = str(patch.get("position") or "center").strip()
    if pos not in VALID_POS:
        pos = "center"

    if mode == "movie":
        art = data.setdefault("artwork", {})
        all_langs = data.get("languages") or []
        primary = all_langs[0] if all_langs else None
        phone_updates = patch.get("phone_updates") or ([{"url": phone, "langs": patch.get("phone_langs") or ([lang] if lang else [primary]), "songs": ["__remaining__"]}] if phone else [])
        wide_updates = patch.get("wide_updates") or ([{"url": wide, "langs": patch.get("wide_langs") or ([lang] if lang else [primary]), "songs": ["__remaining__"]}] if wide else [])

        explicit_phone: set[tuple[str, str]] = set()
        rem_phone_langs: set[str] = set()
        for upd in phone_updates:
            u = str(upd.get("url") or "").strip()
            if not u:
                continue
            u_langs = upd.get("langs") or ([lang] if lang else [primary])
            u_songs = upd.get("songs") or ["__remaining__"]
            if "__remaining__" in u_songs:
                for l in u_langs:
                    if l:
                        rem_phone_langs.add(l)
                    if l == primary or not l:
                        art["phone_cover_url"] = u
                        (art.get("phone_covers_by_lang") or {}).pop(l, None)
                    else:
                        art.setdefault("phone_covers_by_lang", {})[l] = u
            else:
                for slug_t in u_songs:
                    song = next((s for s in data.get("songs", []) if s.get("slug") == slug_t), None)
                    if not song:
                        continue
                    for l in u_langs:
                        ver = (song.get("versions") or {}).get(l)
                        if ver is not None:
                            ver["cover_url"] = u
                            explicit_phone.add((slug_t, l))
        if rem_phone_langs and any("songs" in upd for upd in phone_updates):
            for song in data.get("songs", []):
                for l in rem_phone_langs:
                    if (song.get("slug"), l) not in explicit_phone:
                        ((song.get("versions") or {}).get(l) or {}).pop("cover_url", None)

        explicit_wide: set[tuple[str, str]] = set()
        rem_wide_langs: set[str] = set()
        for upd in wide_updates:
            u = str(upd.get("url") or "").strip()
            if not u:
                continue
            slot_pos = str(upd.get("position") or pos).strip()
            if slot_pos not in VALID_POS:
                slot_pos = pos
            if "songs" in upd:
                u_langs = upd.get("langs") or ([lang] if lang else [primary])
                u_songs = upd.get("songs") or []
                if "__remaining__" in u_songs:
                    for l in u_langs:
                        if l:
                            rem_wide_langs.add(l)
                        if l == primary or not l:
                            art["tv_wide_url"] = u
                            art["tv_position"] = slot_pos
                            (art.get("tv_wide_by_lang") or {}).pop(l, None)
                        else:
                            art.setdefault("tv_wide_by_lang", {})[l] = {"url": u, "position": slot_pos}
                else:
                    for slug_t in u_songs:
                        song = next((s for s in data.get("songs", []) if s.get("slug") == slug_t), None)
                        if not song:
                            continue
                        if all_langs and set(all_langs).issubset(set(u_langs)):
                            song["tv_wide_url"] = u
                            song["tv_position"] = slot_pos
                            for l in u_langs:
                                ((song.get("versions") or {}).get(l) or {}).pop("tv_wide_url", None)
                                ((song.get("versions") or {}).get(l) or {}).pop("tv_position", None)
                                explicit_wide.add((slug_t, l))
                        else:
                            for l in u_langs:
                                ver = (song.get("versions") or {}).get(l)
                                if ver is not None:
                                    ver["tv_wide_url"] = u
                                    ver["tv_position"] = slot_pos
                                    explicit_wide.add((slug_t, l))
            else:
                targets = upd.get("targets") or upd.get("langs") or []
                for target in targets:
                    if target in ("__remaining__", "__movie__"):
                        l = lang or primary
                        if l:
                            rem_wide_langs.add(l)
                        if l == primary or not l:
                            art["tv_wide_url"] = u
                            art["tv_position"] = slot_pos
                            (art.get("tv_wide_by_lang") or {}).pop(l, None)
                        else:
                            art.setdefault("tv_wide_by_lang", {})[l] = {"url": u, "position": slot_pos}
                    elif "targets" in upd:
                        for l in all_langs:
                            explicit_wide.add((target, l))
                        song = next((s for s in data.get("songs", []) if s.get("slug") == target), None)
                        if song:
                            song["tv_wide_url"] = u
                            song["tv_position"] = slot_pos
                    else:
                        if target == primary or not target:
                            art["tv_wide_url"] = u
                            art["tv_position"] = slot_pos
                            (art.get("tv_wide_by_lang") or {}).pop(target, None)
                        else:
                            art.setdefault("tv_wide_by_lang", {})[target] = {"url": u, "position": slot_pos}
        if rem_wide_langs and any(("targets" in upd or "songs" in upd) for upd in wide_updates):
            for song in data.get("songs", []):
                s_slug = song.get("slug")
                if all(l in rem_wide_langs and (s_slug, l) not in explicit_wide for l in all_langs):
                    song.pop("tv_wide_url", None)
                for l in rem_wide_langs:
                    if (s_slug, l) not in explicit_wide:
                        ((song.get("versions") or {}).get(l) or {}).pop("tv_wide_url", None)
                        ((song.get("versions") or {}).get(l) or {}).pop("tv_position", None)
    elif mode == "song":
        song_slug = str(patch.get("song_slug") or "").strip()
        song = next((s for s in data.get("songs", []) if s.get("slug") == song_slug), None)
        if not song:
            raise ValueError(f"Song not found: {song_slug}")
        fb_wide = (lang and (data.get("artwork", {}).get("tv_wide_by_lang") or {}).get(lang, {}).get("url")) or data.get("artwork", {}).get("tv_wide_url") or ""
        fb_phone = (lang and (data.get("artwork", {}).get("phone_covers_by_lang") or {}).get(lang)) or data.get("artwork", {}).get("phone_cover_url") or ""
        if wide and wide != fb_wide:
            song["tv_wide_url"] = wide
            song["tv_position"] = pos
        elif not wide:
            song.pop("tv_wide_url", None)
        phone_updates = patch.get("phone_updates")
        if not phone_updates:
            phone_langs = patch.get("phone_langs")
            if phone_langs:
                target_langs = list(phone_langs)
            elif patch.get("all_langs"):
                target_langs = list((song.get("versions") or {}).keys())
            else:
                target_langs = [lang]
            phone_updates = [{"url": phone, "langs": target_langs}]
        for upd in phone_updates:
            u = str(upd.get("url") or "").strip()
            t_langs = list(upd.get("langs") or [])
            for l in t_langs:
                ver = (song.get("versions") or {}).get(l)
                if ver is not None:
                    if u and (len(phone_updates) > 1 or len(t_langs) > 1 or patch.get("all_langs") or u != fb_phone):
                        ver["cover_url"] = u
                    elif not u and len(phone_updates) == 1:
                        ver.pop("cover_url", None)
    else:
        raise ValueError(f"Invalid patch mode: {mode}")

    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    validate_movie(tmp)
    tmp.replace(path)
    print(f"Applied patch to {path.name}")


if __name__ == "__main__":
    main()
