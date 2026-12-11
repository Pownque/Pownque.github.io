# Pownque.github.io — portfolio site

Hand-rolled static site. No frameworks, no build step, no CDN — edit, commit, push, live.

- **Live:** https://pownque.github.io
- `index.html` — single-file gilded UI (inline CSS + vanilla JS)
- `projects.json` — committed card data; the site reads ONLY this file (no runtime API calls)
- `cards.overrides.json` — hand-written card content (name, tagline, status, stack, highlights, topics, order)
- `build_cards.py` — regenerates `projects.json` from the GitHub API + overrides (stdlib only)
- `assets/` — screenshots/GIFs, résumé PDF

## Regenerating the project cards

```
python build_cards.py          # fetch + merge + write projects.json
python build_cards.py --check  # verify the committed file matches (writes nothing)
python build_cards.py --list   # show public repos + which ones have cards
```

Merge rule: `cards.overrides.json` wins for hand-written fields; the API supplies repo
URLs, description fallbacks, and topics. Re-running is idempotent — output is
deterministic. If the GitHub API is unreachable, the script exits non-zero and
leaves the committed `projects.json` untouched: the site keeps working from the
committed file (that IS the fallback — there are no runtime API dependencies).

Part of a phase-gated portfolio build; plan and research docs live in a private workspace.
