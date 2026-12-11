# Pownque.github.io — portfolio site

**Live: <https://pownque.github.io>** — Seth Luksik (GitHub: Pownque), Pittsburgh / remote.
Hand-rolled static site: one `index.html`, no frameworks, no build step, no CDN, no runtime API calls. Edit → commit → push → live.

The site exists so a stranger can evaluate the projects **without Seth present**: grounded cards, real eval numbers, a dashboard screenshot, a smoke-tested quickstart, and a one-page résumé. Every figure on it comes from the repos' own tests and eval runs — nothing curated out.

## What's in the box

| File | Role |
|---|---|
| `index.html` | The entire site — single file, inline CSS (gilded palette via custom properties) + vanilla JS card renderer |
| `projects.json` | **Generated** card data (4 cards). The site reads ONLY this file. Never hand-edit — regenerate (below) |
| `cards.overrides.json` | Hand-written card content — the source of truth for tagline, status, stack, highlights, topics, order |
| `build_cards.py` | Regenerates `projects.json` from the GitHub API + overrides. Stdlib only (`urllib`/`json`/`argparse`) |
| `assets/` | Published artifacts: dashboard screenshot, résumé PDF |
| `PROJECT_STATUS.md` | Fresh-context resume point: snapshot, commands, open items, pitfalls, truth map |
| `docs/` | `ARCHITECTURE.md` (how it's wired) · `DECISIONS.md` (narrative decision record) |

## Deploy & verify

Push to `main` → GitHub Pages rebuilds (~40–60 s) → live. HTTPS enforced; secret scanning + push protection enabled.

```bash
# served bytes == local bytes (the verification that matters)
curl -s https://pownque.github.io/index.html   -o served-index.html
curl -s https://pownque.github.io/projects.json -o served-projects.json
sha256sum served-index.html index.html served-projects.json projects.json
# browser matrix: desktop + 390×844 — cards render, deep dive renders, zero horizontal overflow
```

## Regenerating the project cards

```bash
python build_cards.py          # fetch + merge + write projects.json
python build_cards.py --check  # verify the committed file matches (writes nothing; exit 0 identical, 1 different)
python build_cards.py --list   # show public repos + which ones have cards
python build_cards.py --api-base https://api.github.invalid   # failure path: exit 2, committed file UNTOUCHED
```

Optional flags: `--user` (default `Pownque`), `--overrides`, `--out`.

Merge rule: `cards.overrides.json` wins for hand-written fields; the API supplies repo URLs, description/tagline fallbacks, and topics. An override whose repo is missing from the public list **aborts the run** — no stale cards. Re-running is idempotent (deterministic output, byte-stable). If the API is unreachable the script exits non-zero and leaves the committed `projects.json` untouched: **the committed file IS the fallback** — the site has zero runtime API dependencies.

**To change a card:** edit `cards.overrides.json` → `python build_cards.py` → `--check` → commit both files.

## Site sections

- **Hero / about** — identity (real name public, `Pownque` as handle line), open-to line.
- **Projects** — cards render client-side from `projects.json` (featured first, then `order`).
- **Flagship deep dive — ticket triage** (`#triage`) — eval table (verbatim from the repo README's worked example), dashboard screenshot, 7-command quickstart. The quickstart was **smoke-tested from a clean clone against a scratch DB**: engine-free browse, graceful empty states, live AI stages, dashboard HTTP 200, 183/183 tests (~9 s).
- **Links** — LinkedIn, résumé PDF, GitHub. Contact policy: LinkedIn or a repo issue — **no public email/phone** (scrapers + git history are irreversible).

## Résumé PDF (cross-project chain)

`assets/seth-luksik-resume.pdf` is a copy, produced from the job-search workspace:

```
D:\AI\job-search\applications\bny-public-variant.md   (source — public variant of the BNY-crafted resume)
        │  python D:\AI\job-search\scripts\make_resume_pdf.py   (reportlab; skips > provenance + --- footer)
        ▼
1-page PDF → leak-grep suite (email / phone / BNY / Horizons / internal checklist = 0 hits)
        → copy to assets/seth-luksik-resume.pdf
```

Rules: the core resume (`resume/Resume V3.4.pdf`) and send-ready application originals are **never edited**; the generic PROJECTS variant (`public-portfolio-resume.md`) stays on disk as a fallback; every render gets the leak-grep suite before publishing.

## Related repos

| Repo | What | Note |
|---|---|---|
| [ticket-triage](https://github.com/Pownque/ticket-triage) | AI-assisted IT ticket triage + golden-set eval harness | Flagship — deep-dive section above; 183 tests, alpha-0.0.3 |
| [cmg-auto-accept](https://github.com/Pownque/cmg-auto-accept) | Firefox extension — auto-accepts the CMG Arena ready popup | Signed `.xpi` = [Release v1.0.0](https://github.com/Pownque/cmg-auto-accept/releases/tag/v1.0.0) (anonymous download; sha256 published in the notes) |
| [subscription-manager](https://github.com/Pownque/subscription-manager) | Zero-dependency subscription tracker, tab-tied server lifecycle | Stdlib only; `subscriptions.db` never committed (real data) |
| [Comfy-Sunset](https://github.com/Pownque/Comfy-Sunset) | Spicetify theme — five schemes; credited contributor to the live Comfy overhaul | Foundations credited: Comfy (NYRI4), Comfy-Shadow (ohitsom) |
| [Pownque](https://github.com/Pownque/Pownque) | Profile README | Source: private workspace `profile-readme/` |

## Docs map

- [`PROJECT_STATUS.md`](PROJECT_STATUS.md) — resume point: snapshot, run/verify commands, open items, pitfalls, truth map
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — page structure, card pipeline, failure model, styling, deploy, verification method
- [`docs/DECISIONS.md`](docs/DECISIONS.md) — every load-bearing decision: choice, alternative, what happened after
- Private workspace (not in this repo): `PLAN.md` (phase gates + acceptance criteria), `RESEARCH.md` (25 cited sources), `DECISIONS-INBOX.md` (append-only execution log)

---

Part of a phase-gated portfolio build (phases 0–5, all complete 2026-12-11). No frameworks were harmed in the making of this site.
