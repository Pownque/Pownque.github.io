# ARCHITECTURE — portfolio site

How the site is wired: the build pipeline, the card data flow, the failure model, styling, deploy, and the verification method. Written 2026-12-11 (v1, phase 5); **updated 2026-12-12 for v2** (Astro + Tailwind static build). Keep it honest — if the wiring changes, change this file.

## Principles

1. **Static build, zero runtime dependencies.** v2 builds a static site with Astro 7 + Tailwind 4 (`npm run build` → `dist/`). No CDN, no runtime API calls, no tracking, no server. The only runtime JS is a ~700-char inline scroll-spy — progressive enhancement; the page is fully usable without it.
2. **No runtime API dependencies.** The site never calls GitHub (or anything else) at runtime. All external data is baked at build time into a committed JSON file.
3. **Grounded facts only.** Every number on the site comes from a repo's own tests or eval runs; every claim about a project is verifiable by clicking through to the repo. Nothing is curated out.
4. **Verify with bytes, not vibes.** Published files are checked served-vs-local by sha256; layout is checked in a real browser at two viewports plus a layout-shift (CLS) measurement.

## Build pipeline (v2)

```
src/pages/index.astro  ──►  Astro 7 (static output)  ──►  dist/index.html
src/components/*.astro        │                           dist/_astro/*.css
src/layouts/Layout.astro      │                           dist/fonts/*.woff2
src/styles/global.css ────────┘                           dist/assets/*   (copied)
                                                          dist/projects.json (copied)
                                                          dist/docs/*        (copied)
```

- **Layout / components**: `Layout.astro` owns `<head>` (title, description, theme-color, favicon set, og/twitter/canonical meta, font preloads) and the page shell; section components (Navbar, Hero, About, Projects, ProjectCard, DeepDive, Links, Footer) compose in `pages/index.astro`.
- **Tailwind 4** is wired through `@tailwindcss/vite` (CSS-first config in `global.css`); the gilded design tokens are CSS custom properties — one place to re-theme.
- **`copyRootAssets` hook** (`astro.config.mjs`, on `astro:build:done`): copies `projects.json`, `assets/`, and `docs/` from the repo root into `dist/` so the legacy URLs are preserved — both the workflow build and the legacy fallback serve the same addresses (URL-preservation decision, PLAN-V2 D.3).
- **Self-hosted fonts**: Geist + Geist Mono variable latin woff2 live in `public/fonts/`, referenced by `@font-face` with `font-display:swap`. Zero CDN, zero external font requests.

## Card data pipeline

```
GitHub REST API                     cards.overrides.json
/users/Pownque/repos   ─┐            (hand-written: name, tagline,
/repos/Pownque/<r>/topics ─┤             status, stack, highlights,
        │                   ├─►  build_cards.py  ──►  projects.json  ──►  Astro build
        └── merge rules ────┘        (stdlib)                          (content-collection
                                                                        loader + zod schema)
```

- **`build_cards.py` is unchanged from v1**: overrides win for every hand-written field; the API supplies repo URLs, description/tagline fallbacks, and topics; a missing repo aborts the run; output is deterministic and idempotent (`--check` proves it: exit 0 identical, 1 different); API unreachable → exit 2, committed file untouched.
- **v2 consumption**: `src/content.config.ts` defines a typed collection that reads the committed `projects.json` at build time and validates every card against a zod schema (`id`, `name`, `tagline`, `status`, `stack`, `repo`, `highlights`, `topics`, `featured`, `order`). **A malformed card fails the build** — the schema is the grounding gate. Cards render server-side into static HTML; there is no client-side fetch.

## Failure model

| Failure | Behavior |
|---|---|
| GitHub API unreachable / rate-limited | `build_cards.py` exits 2 with a clear message; committed `projects.json` untouched. The build keeps working — the committed file IS the fallback. |
| Override repo missing from public list | Run aborts before writing; no stale cards. |
| Malformed card in `projects.json` | `npm run build` fails on the zod schema — caught at build time, never shipped. |
| JS disabled | Cards still render (baked at build time); only the scroll-spy nav highlight is lost. Everything remains readable. |
| Browser without `animation-timeline` support | Scroll-reveal animations are skipped; content is visible by default (see Styling). |

## Styling

- Dark gilded palette via CSS custom properties (`--bg`, `--surface`, `--surface2`, `--border`, `--text`, `--muted`, `--gold`, `--gold-dim`) — one place to re-theme.
- **Geist** (sans) + **Geist Mono** (mono accents), self-hosted variable woff2, `font-display:swap`.
- Responsive: the asymmetric hero and 2-column card grid collapse at ≤1100px / ≤1000px; the deep-dive grid collapses at ≤1100px; the nav wraps with ≥44px tap targets at ≤640px. `min-width:0` on grid children prevents overflow.
- **Motion is guarded (v2-D4)**: scroll-reveals (`.reveal`) and card hover only apply inside `@media (prefers-reduced-motion:no-preference)` AND `@supports (animation-timeline:view())`. Users who prefer reduced motion — or browsers without scroll-driven animations — get fully static, visible content. Content is never hidden behind an animation.
- Deep-dive table wrapped in `.tablewrap { overflow-x:auto }`; the quickstart `pre` scrolls horizontally rather than breaking the page.

## Deploy

`git push` to `main` → the **Deploy to GitHub Pages** workflow (`.github/workflows/deploy.yml`): `actions/checkout@v7` → `withastro/action@v6` (npm ci + build + upload `dist/`) → `actions/deploy-pages@v5`. Pages source = **GitHub Actions**. ~1 min to live. HTTPS enforced; secret scanning + push protection enabled. Concurrency group `pages`, `cancel-in-progress: false`.

**Rollback**: a root `.nojekyll` + flipping the Pages source to `legacy` (REST **PUT** — `PATCH` returns a 404) makes Jekyll copy the repo root as-is, so the untouched v1 `index.html` serves. Flipping `build_type` does not trigger a rebuild — no dark window.

## Résumé pipeline (cross-project)

The résumé PDF is an artifact of the job-search workspace, copied in:
`applications/bny-public-variant.md` → `scripts/make_resume_pdf.py` (reportlab; registers Arial TTF because Helvetica mis-encodes U+2022; skips `>` provenance blockquotes and stops at the first `---` footer) → 1-page PDF → **leak-grep suite** (email local-part / phone prefix / "BNY" / "Horizons" / internal checklist = 0 hits) → copy to `assets/seth-luksik-resume.pdf`. The core resume and send-ready originals are never edited; the generic PROJECTS variant stays on disk as a fallback.

## Verification method (what "done" means here)

1. **Bytes**: `sha256sum` served file == local `dist/` file for index.html and the CSS. Actions lag ~1 min — wait, don't re-push.
2. **Browser matrix**: live, desktop + 390×844 — card count/names, deep-dive elements present, image `naturalWidth > 0`, `scrollWidth <= innerWidth` (no horizontal overflow), **CLS 0** (PerformanceObserver `layout-shift`), and the scroll-spy activating each section plus the bottom guard.
3. **Clean-clone smoke**: every command documented for strangers is run from a fresh clone in a throwaway directory (`npm ci` → `npm run build` → `build_cards.py --check`), plus the ticket-triage quickstart suite.
4. **Anonymous probes**: release assets downloaded with no auth/cookies and sha-compared; link sweeps return 200 (LinkedIn's 999 is its bot wall, not a broken link).
5. **Idempotence**: two consecutive `build_cards.py` runs are byte-identical; `--check` exits 0.

## Repo topology

This repo (`Pownque/Pownque.github.io`) is the site + its docs. Siblings: `ticket-triage` (flagship; deep-dive data), `cmg-auto-accept` (+ Release v1.0.0 with the signed `.xpi`), `subscription-manager`, `Comfy-Sunset`, and `Pownque/Pownque` (profile README). Plan, research, and the decision log live in the private workspace (`D:\AI\portfolio-site\`) — see the README docs map.