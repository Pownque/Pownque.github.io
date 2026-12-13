#!/usr/bin/env python3
"""build_cards.py — regenerate projects.json from GitHub API data + hand-written overrides.

Build-time tool for the portfolio site (PLAN.md phase 3). Stdlib only — no pip,
no runtime dependency: the site reads the COMMITTED projects.json and never
calls the API itself. If this script cannot reach the API, it exits non-zero
and leaves the committed projects.json untouched — the site keeps working
(that committed file IS the fallback).

Usage:
  python build_cards.py              fetch + merge + write projects.json
  python build_cards.py --check      same, but compare with the committed file
                                     (exit 0 identical / 1 different / 2 API failure)
  python build_cards.py --list       list public repos + card coverage; write nothing
  python build_cards.py --api-base URL   override API base (failure/offline testing)
  python build_cards.py --user NAME      GitHub user (default: Pownque)

Merge rule: cards.overrides.json (hand-written: name, tagline, status, stack,
highlights, topics, featured, order) wins; the API supplies the repo URL, the
description fallback, and topics for repos without a curated override list.
A repo named in the overrides but missing from the public repo list aborts the
run — no stale cards for deleted or renamed repos. An override carrying
"private": true is the explicit opt-out: its card is hand-written data only
(no API lookup, no topics fetch, empty repo URL) — for projects with no
public repo (the local AI harness, owner decision 2026-12-13).
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
UA = "build-cards.py (portfolio-site; stdlib urllib)"


def fetch_json(url: str, timeout: float = 15.0):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": UA,
    })
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status} for {url}")
        return json.loads(resp.read().decode("utf-8"))


def load_overrides(path: Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_cards(user: str, api_base: str, overrides: dict) -> list[dict]:
    repos = fetch_json(f"{api_base}/users/{user}/repos?per_page=100")
    if not isinstance(repos, list):
        raise RuntimeError("unexpected /repos payload")
    public = {r["name"]: r for r in repos if not r.get("fork")}
    cards = []
    for name in sorted(overrides, key=lambda n: overrides[n].get("order", 99)):
        ov = overrides[name]
        api = public.get(name)
        if api is None and not ov.get("private"):
            raise SystemExit(
                f"error: repo '{name}' is in the overrides but not in the public "
                f"repo list for {user} — refusing to write a stale card "
                f"(deleted or renamed? A hand-written no-repo card needs "
                f'"private": true in its override)'
            )
        if api is None:
            # Private / no-repo card (owner decision 2026-12-13): hand-written
            # data only — no GitHub API lookup, no topics fetch, empty repo URL.
            cards.append({
                "id": ov.get("id", name),
                "name": ov.get("name", name),
                "tagline": ov.get("tagline") or "",
                "status": ov.get("status", ""),
                "stack": ov.get("stack", []),
                "repo": "",
                "deepdive": ov.get("deepdive", ""),
                "highlights": ov.get("highlights", []),
                "topics": ov.get("topics", []),
                "featured": ov.get("featured", False),
                "order": ov.get("order", 99),
            })
            continue
        try:
            topics = fetch_json(f"{api_base}/repos/{user}/{name}/topics").get("names", [])
        except Exception:
            topics = []  # topics are cosmetic — never fail the whole build over them
        card = {
            "id": name,
            "name": ov.get("name", api["name"]),
            "tagline": ov.get("tagline") or api.get("description") or "",
            "status": ov.get("status", ""),
            "stack": ov.get("stack", []),
            "repo": api["html_url"],
            "deepdive": ov.get("deepdive", ""),
            "highlights": ov.get("highlights", []),
            "topics": ov.get("topics") or topics[:6],
            "featured": ov.get("featured", False),
            "order": ov.get("order", 99),
        }
        cards.append(card)
    cards.sort(key=lambda c: c["order"])
    return cards


def render(cards: list[dict]) -> str:
    return json.dumps(cards, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--user", default="Pownque")
    ap.add_argument("--api-base", default="https://api.github.com")
    ap.add_argument("--overrides", default=str(HERE / "cards.overrides.json"))
    ap.add_argument("--out", default=str(HERE / "projects.json"))
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true",
                      help="compare generated output with the committed file; write nothing")
    mode.add_argument("--list", action="store_true",
                      help="list public repos + card coverage; write nothing")
    args = ap.parse_args()

    try:
        overrides = load_overrides(Path(args.overrides))
    except (OSError, ValueError) as e:
        print(f"error: cannot read overrides {args.overrides}: {e}", file=sys.stderr)
        return 2

    if args.list:
        try:
            repos = fetch_json(f"{args.api_base}/users/{args.user}/repos?per_page=100")
        except (OSError, RuntimeError, ValueError) as e:
            print(f"error: API unreachable: {e}", file=sys.stderr)
            return 2
        for r in sorted(repos, key=lambda r: r["name"].lower()):
            mark = "card" if r["name"] in overrides else "    "
            print(f"{mark}  {r['name']:<28} {r.get('description') or ''}")
        print(f"\n{len(repos)} public repos; {len(overrides)} have card overrides "
              f"(marked 'card'). Forks are excluded from cards.")
        return 0

    try:
        cards = build_cards(args.user, args.api_base, overrides)
        text = render(cards)
    except SystemExit:
        raise
    except (OSError, RuntimeError, ValueError) as e:
        print(f"error: GitHub API unreachable or bad payload: {e}", file=sys.stderr)
        print("the committed projects.json is UNTOUCHED — the site keeps working "
              "from the committed file (that is the fallback).", file=sys.stderr)
        return 2

    out = Path(args.out)
    if args.check:
        committed = out.read_text(encoding="utf-8") if out.exists() else None
        if committed == text:
            print(f"OK: generated projects.json is byte-identical to the committed "
                  f"file ({len(cards)} cards).")
            return 0
        print(f"DIFFERENT: generated output differs from {out} — "
              f"run without --check to rewrite.", file=sys.stderr)
        return 1

    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {out} ({len(cards)} cards)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())