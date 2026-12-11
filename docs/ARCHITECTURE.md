# ARCHITECTURE — portfolio site

How the site is wired: page structure, the card data pipeline, the failure model, styling, deploy, and the verification method. Written 2026-12-11 (phase 5); keep it honest — if the wiring changes, change this file.

## Principles

1. **Zero dependencies, zero build step.** One `index.html` with inline CSS and vanilla JS. No frameworks, no CDN, no bundler, no `node_modules` to rot. Edit → commit → push → live.
2. **No runtime API dependencies.** The site never calls GitHub (or anything else) at runtime. All external data is baked at build time into a committed JSON file.
3. **Grounded facts only.** Every number on the site comes from a repo's own tests or eval runs; every claim about a project is verifiable by clicking through to the repo. Nothing is curated out.
4. **Verify with bytes, not vibes.** Published files are checked served-vs-local by sha256; layout is checked in a real browser at two viewports.

## Page structure

`index.html` (~11 KB, single file), top to bottom:

- **Header/hero** — name (real name public per owner decision), subtitle, handle line (location · remote · GitHub), lede, nav (about / projects / deep dive / links / github).
- **`#about`** — background, house style, explicit open-to line.
- **`#projects`** — an empty `<div class="cards" id="cards">` plus a `<p id="card-fallback">`. The inline `<script>` at the bottom fetches `projects.json`, sorts by `order`, and renders one `<article class="card">` per entry (name, tagline, status pill, stack chips, highlights, topics, repo link). If the fetch fails, the fallback paragraph explains where the data lives.
- **`#triage`** — the flagship deep dive, fully static HTML: intro, eval table (6 metrics), dashboard `<figure>` (screenshot + caption), quickstart `<pre>`, notes. No JS involved.
- **`#links`** — LinkedIn, résumé PDF, GitHub, contact policy line.
- **Footer** — the no-frameworks statement.

## Card data pipeline

```
GitHub REST API                     cards.overrides.json
/users/Pownque/repos   ─┐            (hand-written: name, tagline,
/repos/Pownque/<r>/topics ─┤             status, stack, highlights,
        │                   ├─►  build_cards.py  ──►  projects.json  ──►  site (fetch + render)
        └── merge rules ────┘        (stdlib: urllib, json, argparse)
```

- **Endpoints**: `GET /users/<user>/repos` + per-repo `GET /repos/<user>/<repo>/topics`. Unauthenticated, explicit User-Agent, 10 s timeout. `--user` / `--api-base` / `--overrides` / `--out` override the defaults.
- **Merge rule**: overrides win for every hand-written field; the API supplies the repo URL, description/tagline fallbacks, and topics. Fields split *auto* vs *override* so metadata never overwrites a considered sentence.
- **Abort rule**: an override whose repo is missing from the public list aborts the run with a clear message and writes nothing — no stale cards for deleted/private repos.
- **Ordering**: deterministic — featured first, then override `order`. Byte-stable across runs (idempotent; `--check` proves it: exit 0 identical, 1 different).
- **Modes**: default (write), `--check` (compare, write nothing), `--list` (repos + card coverage).
- **Output shape note**: `json.dumps` expands inline arrays, so a generated file can differ from a hand-written one in *formatting only* — phase 3 verified semantic identity field-by-field ("IDENTICAL VALUES"). Output is canonical **LF**: the script writes `newline="\n"` and `.gitattributes` pins `eol=lf` repo-wide — the phase-5 cold-start smoke caught a false CRLF-checkout diff on `autocrlf=true` machines before the pin.

## Failure model

| Failure | Behavior |
|---|---|
| GitHub API unreachable / rate-limited | `build_cards.py` exits 2 with a clear message; committed `projects.json` untouched. The site keeps working — the committed file IS the fallback. |
| Override repo missing from public list | Run aborts before writing; no stale cards. |
| `projects.json` fetch fails in the browser | Card renderer's catch swaps in the fallback paragraph (data is committed; viewable on GitHub). |
| JS disabled | Same fallback message; the deep-dive section and everything else static still render. |

## Styling

- Dark gilded palette via CSS custom properties (`--bg`, `--surface`, `--border`, `--text`, `--muted`, `--gold`, `--gold-dim`) — one place to re-theme.
- Monospace stack (Cascadia Code → Consolas → SF Mono → Menlo), `overflow-wrap:anywhere` on the body.
- Cards: `grid-template-columns: repeat(auto-fit, minmax(min(100%,300px),1fr))` — reflows from 1920px to phone width with no media queries for the grid itself.
- Deep-dive table wrapped in `.tablewrap { overflow-x:auto }` so narrow viewports scroll the table instead of the page; screenshot `max-width:100%`.
- Section headings carry a gold `// ` prefix (`h2::before`, `.subhead::before`) — the house style.

## Deploy

`git push` to `main` → GitHub Pages (source: branch root) rebuilds in ~40–60 s → live at <https://pownque.github.io>. HTTPS enforced. Secret scanning + push protection enabled on the repo (and all sibling repos). No workflow files, no artifacts — the repo root IS the site.

## Résumé pipeline (cross-project)

The résumé PDF is an artifact of the job-search workspace, copied in:
`applications/bny-public-variant.md` → `scripts/make_resume_pdf.py` (reportlab; registers Arial TTF because Helvetica mis-encodes U+2022; skips `>` provenance blockquotes and stops at the first `---` footer) → 1-page PDF → **leak-grep suite** (email local-part / phone prefix / "BNY" / "Horizons" / internal checklist = 0 hits) → copy to `assets/seth-luksik-resume.pdf`. The core resume and send-ready originals are never edited; the generic PROJECTS variant stays on disk as a fallback.

## Verification method (what "done" means here)

1. **Bytes**: `sha256sum` served file == local file for every published artifact (index.html, projects.json, assets). Pages lag ~40–60 s — wait, don't re-push.
2. **Browser matrix**: desktop + 390×844 — card count/names, deep-dive elements present, image `naturalWidth > 0`, `scrollWidth - clientWidth == 0` (no horizontal overflow).
3. **Clean-clone smoke**: every command documented for strangers is run from a fresh clone in a throwaway directory against scratch state (the quickstart suite: build → browse → engine-check → AI stages → serve → tests).
4. **Anonymous probes**: release assets downloaded with no auth/cookies and sha-compared; link sweeps return 200 (LinkedIn's 999 is its bot wall, not a broken link).
5. **Idempotence**: two consecutive `build_cards.py` runs are byte-identical; `--check` exits 0.

## Repo topology

This repo (`Pownque/Pownque.github.io`) is the site + its docs. Siblings: `ticket-triage` (flagship; deep-dive data), `cmg-auto-accept` (+ Release v1.0.0 with the signed `.xpi`), `subscription-manager`, `Comfy-Sunset`, and `Pownque/Pownque` (profile README). Plan, research, and the decision log live in the private workspace (`D:\AI\portfolio-site\`) — see the README docs map.
