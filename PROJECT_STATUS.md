# PROJECT_STATUS — portfolio site repo

**Fresh-context resume point.** Snapshot: 2026-12-12. **The live site is v2** at <https://pownque.github.io> — an Astro 7 + Tailwind 4 static build deployed by GitHub Actions. v1 (hand-rolled single `index.html`) shipped 2026-12-11 (phases 0–5); the v2 overhaul (direction B) shipped 2026-12-12 (v2 phases 0–4 complete + verified; phase 5 = these docs). Commit chain: v1 root b96a04d → … → v2 257494f → 40bd0c3 (Astro+Tailwind) → cee0ab9 (meta+assets) → eca7103 (spy guard) → 582bfc9 (Actions workflow) → 5660c6d (.nojekyll) → phase-5 docs.

## Current state

- **Site**: Astro 7.5.1 + Tailwind 4.3.5 static build (`src/` → `dist/`). One page: hero/about (asymmetric + proof panel), projects (4 cards), #triage deep dive, links. Browser-verified live at desktop + 390×844: zero overflow, **CLS 0**, scroll-spy nav + bottom guard fire.
- **Cards**: rendered **at build time** from committed `projects.json` via a typed content-collection loader (`src/content.config.ts`) — a zod schema is the build-time grounding gate (a malformed card fails the build). `build_cards.py` (stdlib) still regenerates `projects.json` from the GitHub API + `cards.overrides.json` (overrides win; missing repo aborts; idempotent; `--check`/`--list`/`--api-base`/`--user`).
- **Fonts / meta**: Geist + Geist Mono self-hosted (variable latin woff2, zero CDN, `font-display:swap`). Favicon set (svg / ico 16-32-48 / apple-touch) + branded 1200×630 `og-image.png` + full og/twitter/canonical meta.
- **Deploy**: GitHub Actions (`.github/workflows/deploy.yml`: checkout@v7 + withastro/action@v6 + deploy-pages@v5). Pages source = **workflow**. A `copyRootAssets` hook preserves the legacy URLs (`/projects.json`, `/assets/*`, `/docs/*`) inside dist.
- **Rollback**: root `.nojekyll` + flip Pages source to `legacy` (REST **PUT**) → Jekyll serves the repo root as-is → the untouched v1 `index.html` serves. Dry-tested both directions; no dark window.
- **Perf**: ~137 KB total runtime weight; 1 inline script (scroll-spy), 0 external; CLS 0.
- **Deep dive / résumé / CMG**: unchanged from v1 — eval table verbatim from the ticket-triage README, dashboard screenshot, quickstart smoke-tested from a clean clone; résumé = BNY-crafted public variant (1 page, leak-grep clean); CMG signed `.xpi` = Release v1.0.0 (anonymous sha256-verified download).

## Run / verify commands

```bash
# site build
npm ci
npm run build          # astro build -> dist/
npm run preview        # serve dist/ at :4321
npm run dev            # HMR dev server

# cards
python build_cards.py --check   # committed projects.json matches generated? exit 0 identical / 1 different
python build_cards.py           # regenerate (needs network to api.github.com)
python build_cards.py --list    # public repos + card coverage
python build_cards.py --api-base https://api.github.invalid   # failure path: exit 2, file untouched

# served-vs-local verification (after a push; Actions deploy ~1 min)
npm run build
curl -s https://pownque.github.io/ -o s1 && sha256sum s1 dist/index.html

# Pages source flip (rollback / restore) — PUT only; PATCH returns a misleading 404
gh api repos/Pownque/Pownque.github.io/pages -X PUT -f build_type=legacy    # back to v1
gh api repos/Pownque/Pownque.github.io/pages --jq .build_type               # verify
```

## Open items

- **Owner manual steps** (no API exists / his call): repo pinning (profile → "Customize your pins"; suggested: this repo, ticket-triage, cmg-auto-accept, subscription-manager, Comfy-Sunset); one click on the LinkedIn link (auto-probe = HTTP 999 bot wall, inconclusive); optional GitHub display-name change.
- **Optional LinkedIn paste-preview**: confirm the og:image card renders when the URL is pasted into a LinkedIn message (his contact channel). Not a gate. The Meta Sharing Debugger check was **dropped** — owner has no Facebook account (2026-12-12).
- **Time-boxed decision**: public résumé = BNY variant "for now" (owner, 12-11 ~17:05 ET). Swap = render a different `.md` from `applications/` through the same pipeline + leak greps.
- **v1.1 candidates** (researched, parked): baked demo mode (static sample results, engine-free — top candidate), eval-diff UI, KB-gap worklist, draft replies, SLA/aging countdown, analytics. Hosted backend explicitly deferred (cost/fragility).
- **Comfy-Sunset**: repo README says "no plans to maintain" — card status says "public"; update `cards.overrides.json` if his stance changes.

## Pitfalls

- **Pages source flip is PUT-only** — `gh api .../pages -X PATCH -f build_type=...` returns a bare `404 Not Found` that looks like a permissions error but is a **method** error. Use `-X PUT`. Verified 2026-12-12. Flipping does not trigger a rebuild (no dark window).
- **Never hand-edit `projects.json`** — it's generated. Edit `cards.overrides.json` → `build_cards.py` → `--check` → `npm run build`.
- **The Astro build is the grounding gate** — a malformed card (schema violation) fails `npm run build`. Fix the data; don't bypass the schema.
- **Browser-harness daemon**: IntersectionObserver suspends in hidden/background tabs (scroll-spy reads "none") — activate the tab before spy checks. The daemon occasionally fails restarting with `PermissionError … .port` (WinError 5): retrying recovers it. The harness also prepends 🐴 to every `document.title` (a session marker, NOT a site issue — served bytes are clean).
- **state-keeper cron rewrites `D:\AI\experience\STATE.md`** every ~30 min: read immediately before patching; a first-try "could not find a match" is the cron interfering, not a bad anchor.
- **Actions deploy lag**: served bytes update ~1 min after push. A sha mismatch right after pushing means "wait", not "re-push".
- **Line endings**: `.gitattributes` pins LF (`* text=auto eol=lf`). This machine's git sets `core.autocrlf=true`, so without the pin fresh clones check out CRLF while `build_cards.py` writes LF — a false "modified" diff. Don't remove the pin.
- **AI-stage commands hit the single-slot local engine** (localhost:8080): run `engine-check` first; requests queue behind any active session; never touch the 768 MiB RAM floor.
- **Résumé renders**: run the leak-grep suite (email / phone / BNY / Horizons / internal checklist = 0 hits) after EVERY render, before publishing.
- **subscription-manager (related repo)**: `subscriptions.db` holds real data — never committed. Re-assert before any subs commit.
- **Repo pinning has no API** (GraphQL: no `pinRepository`; REST: 404) — profile UI only, owner does it.
- **Credentials**: gh token lives in the Windows keyring; never print it or embed it in remote URLs.

## Truth map

| Thing | Source of truth | Rule |
|---|---|---|
| Site content (live) | `src/` components + `projects.json` → `npm run build` | Edit source, rebuild, push → Actions deploys |
| Card copy (tagline/status/highlights/order) | `cards.overrides.json` | Hand-written fields win over API metadata |
| Card data the build reads | `projects.json` | GENERATED — regenerate, never edit |
| Card facts (repo URLs/topics/descriptions) | GitHub API via `build_cards.py` | Grounded at build time; missing repo = abort |
| Deploy | `.github/workflows/deploy.yml` + Pages source = workflow | Push to main → Actions builds + deploys |
| Rollback | root `.nojekyll` + v1 `index.html` | Flip Pages source to `legacy` (PUT) |
| Résumé PDF | `assets/seth-luksik-resume.pdf` | Copy — rebuild via the job-search chain |
| Résumé content | `D:\AI\job-search\applications\bny-public-variant.md` | Public variant; core resume + originals never edited |
| Deep-dive numbers | ticket-triage repo README eval table | Verbatim; re-smoke after any tt change |
| Execution + decision log | `D:\AI\portfolio-site\DECISIONS-INBOX.md` (private) | Append-only |
| v2 phase gates / acceptance | `D:\AI\portfolio-site\PLAN-V2.md` (private) | Phases 0–5 |
| Research + sources | `D:\AI\portfolio-site\RESEARCH-V2.md` (private) | Cited sources; v1.1 backlog in §A.4/§C.3 |
| Profile README | `D:\AI\portfolio-site\profile-readme\README.md` (private) → repo `Pownque/Pownque` | Edit source, push that repo |