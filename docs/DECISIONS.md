# DECISIONS — portfolio site (narrative record)

Every load-bearing decision in this build: the choice, the alternative, and what happened after shipping. Chronological by theme, not strictly by date. The append-only execution log (with owner quotes and timestamps) lives in the private workspace's `DECISIONS-INBOX.md`; this file is the durable narrative for anyone reading the repo.

## 1. Hand-rolled static site, gilded, zero dependencies

**Choice**: one `index.html`, inline CSS + vanilla JS, no frameworks/CDN/build step. **Alternative**: a framework site (React/Astro/etc.) or a generated theme. **Why**: nothing to rot, nothing to configure, edit→push→live; the owner's visual language (dark grey + gold) is a handful of CSS custom properties. **After**: the whole site is ~11 KB; two browser-matrix checks per change catch regressions; no dependency churn has occurred or will.

## 2. GitHub Pages on `<user>.github.io`

**Choice**: free subdomain, repo-root source. **Alternative**: other hosts; custom domain (supported later via CNAME). **Why**: recruiters live on GitHub; the site and the code it describes share one place. **After**: Pages built in ~40 s on first push and has stayed predictable since; HTTPS enforced automatically.

## 3. Build-time baked `projects.json` with a committed fallback

**Choice**: `build_cards.py` bakes card data at build time; the site reads only the committed JSON. **Alternative**: client-side fetch of the GitHub API (live stars/topics). **Why**: rate limits and fragility for zero recruiter value; determinism; the site must work even if the API is down. **After**: the failure path was demonstrated for real (`--api-base https://api.github.invalid` → exit 2, file untouched); idempotence proven by byte-identical re-runs.

## 4. Overrides-win merge + abort on missing repos

**Choice**: hand-written fields always win; an override whose repo vanished from the public list aborts the run. **Alternative**: API metadata only, or silent skip. **Why**: metadata can't tell a recruiter *why* a project matters; stale cards for deleted repos are worse than no cards. **After**: the 4th card (Comfy-Sunset) was added purely through the override layer — no code change.

## 5. Real name public; handle kept; noreply commits

**Choice**: "Seth Luksik" leads the site and profile; `Pownque` stays as the visible handle line; commit authorship uses the GitHub noreply email. **Alternative**: handle-only presence, or a full history scrub. **Why (owner, 12-11)**: "the website is used to promote my projects so wouldnt it make sense to promote myself on them?" — and when offered a pre-push history scrub of the old `seth8@localhost` identity, he declined: the real name goes public as-is. **After**: phase 0 had already re-cut the 16-commit ticket-triage history to the real identity (tree-identical, messages/dates preserved), so the public record is consistent everywhere.

## 6. LinkedIn-only contact — no public email/phone

**Choice**: contact = LinkedIn + "open an issue on any project repo". **Alternative**: publishing email/phone. **Why**: publishing is irreversible (scrapers + git history); the owner chose the LinkedIn approach when offered. **After**: the résumé PDF went through a leak-grep suite on every render to enforce it; a one-word opt-in remains available and was not taken.

## 7. Public résumé = BNY-crafted variant, "for now"

**Choice**: publish the BNY-crafted variant (1 page) as `assets/seth-luksik-resume.pdf`. **Alternative**: the generic PROJECTS variant. **Why (owner, 12-11 ~17:05 ET)**: BNY is the most likely next prospect. The Horizons apprenticeship mention was removed from the public side at his direction (~17:20 ET, "not relavant to where I'll be going moving forward"). **After**: generic variant kept on disk as a one-render fallback; send-ready application originals and the core resume never touched; BNY provenance lives only in renderer-skipped sections, and every render passes the leak-grep suite.

## 8. Comfy-Sunset carded — grounded, credited, contributor-framed

**Choice**: card the 4th repo with verified facts only, framed as *contributor* to others' work. **Alternative**: skip the repo (its README says "no plans to maintain"), or author-framing. **Why**: the owner asked for it ("one of my OG projects") and claimed his themes ship in the live Spicetify Comfy overhaul — the claim was **verified first-hand before writing anything**: he is a listed contributor to Comfy-Themes/Spicetify (810★), and the overhaul genuinely ships a Sunset scheme (`[Sunset]` in `Comfy/color.ini`, Sunset section in their README). His rule: "Ya give credit where credit is due. I'm just a contributor to their greater project" — so the tagline says "credited contributor", and the card credits Comfy (NYRI4) + Comfy-Shadow (ohitsom) as foundations. **After**: the softer wording is both more humble and more accurate; the grounding evidence is logged in DECISIONS-INBOX.

## 9. Flagship demo surface = screenshot + eval table + quickstart (no live demo)

**Choice**: the deep-dive section shows the dashboard screenshot, the real eval table, and a smoke-tested quickstart. **Alternative**: a live hosted demo or a baked demo mode. **Why**: honest for a local-first app (RESEARCH §C.3 deferred hosted backends — cost/fragility); the eval table is the actual differentiator ("most portfolio AI toys generate; almost none measure"). **After**: every quickstart command was run from a clean clone against a scratch DB before publication — including the empty-state degradation check; baked demo mode is the parked v1.1 candidate.

## 10. Signed `.xpi` via GitHub Release asset

**Choice**: publish the AMO-signed `.xpi` as a Release asset on `cmg-auto-accept` (v1.0.0), sha256 in the notes. **Alternative**: an AMO listing link, or hand-sending the file. **Why**: unlisted/self-distributed add-ons have **no public AMO page** — verified: the Developer Hub download URL 404s for anonymous users and the listing URL 404s too; Mozilla's rule is that self-distributed versions must be distributed by the developer. A Release asset gives an anonymous, versioned, integrity-checkable download. **After**: the anonymous download was verified byte-identical (sha256) with no auth; the README's distribution line now points at the Release; standing rule — never distribute the unsigned build.

## 11. Phase gates with owner greenlight

**Choice**: phases 0–5, each built to its written acceptance criterion, verified with real tool output, then stop and report. **Alternative**: build continuously. **Why**: the owner's working convention — he greenlights each phase. **After**: all six phases landed 2026-12-11 with acceptance evidence in DECISIONS-INBOX (smoke suites, sha comparisons, browser matrices, anonymous probes).

## 12. Identity hygiene before anything public

**Choice**: phase 0 = real git identity (global + repo-local noreply), 16-commit history re-cut off the `seth8@localhost` placeholder (manual `commit-tree` chain after `filter-branch` failed; tree-diff empty, messages byte-exact, tagger dates preserved), tags re-pointed, backup branch held until the verified push, then deleted. PII/secret grep passes over every repo. **Alternative**: push as-is and fix later. **Why**: git history is forever and scraping is instant. **After**: a scratch clone attributes correctly; zero `seth8` hits anywhere public; secret scanning + push protection enabled on all six repos.

## 13. v2 overhaul — owner-directed presentation redesign (direction B)

**Choice**: rebuild the presentation layer (Astro static build, direction B "strong-fit": Geist/Geist Mono, asymmetric hero + proof panel, flagship-span card, sticky nav + scroll-spy) while keeping the grounded content layer intact. **Alternative**: keep the v1 hand-rolled single file; or a full framework migration that changes the content contract. **Why (owner, 12-11 ~21:10 ET)**: functionality and grounding are settled, but the presentation "looks like something a college kid throw together for a project" — it needed screen utilization, a modern layout, and clean navigability. **After**: v2 shipped 2026-12-12; the content-freeze rule was enforced (every fact carried verbatim from v1 + repo docs; `build_cards.py --check` green throughout); direction B was owner-delegated then confirmed.

## 14. Astro 7 static + Tailwind 4; hosting stays GitHub Pages

**Choice**: Astro 7.5.1 static output + Tailwind 4.3.5 (CSS-first), deployed by GitHub Actions; Pages source flipped to `workflow`. **Alternative**: Eleventy (also static, fine); Next.js/Remix (SSR — overkill for a static portfolio); keep the zero-build v1. **Why (v2-D1)**: build-time rendering bakes the cards into HTML (no client fetch); the typed content loader gives a build-time grounding gate; static output preserves the "no server, no runtime API" principle. The owner's no-framework constraint was revisitable, not absolute. **After**: first Actions deploy green; served bytes sha256 == local build; the legacy Jekyll build stopped firing (no more red X on push).

## 15. Self-hosted fonts — zero CDN (v2-D3)

**Choice**: Geist + Geist Mono variable latin woff2 self-hosted in `public/fonts/`, `font-display:swap`. **Alternative**: Google Fonts CDN; system font stack. **Why**: the footer's promise ("no CDN") and zero external origins is a design principle; a recruiter on a locked-down network shouldn't hit third-party requests; it also removes a privacy/telemetry surface. **After**: verified live — resource origins = [pownque.github.io] only; both fonts load locally.

## 16. Motion guarded, reduced-motion respected (v2-D4)

**Choice**: scroll-reveals + card hover behind a double guard — `@media (prefers-reduced-motion:no-preference)` AND `@supports (animation-timeline:view())`. **Alternative**: JS-driven motion (Framer Motion / `motion`); unguarded CSS animations. **Why**: content must never be hidden behind an animation (browsers without scroll-driven animations, or users who prefer reduced motion, see static visible content); no JS dependency for polish. **After**: 4 `.reveal` elements, all guarded; CLS 0 on live; content visible by default.

## 17. Scroll-spy bottom guard (owner decision b)

**Choice**: add a 4-line bottom-of-page guard to the scroll-spy: at max scroll, force the last nav link ("links") active. **Alternative**: (a) leave the inherited edge; (c) a taller footer. **Why**: at 1920×1080 the `#links` section's top lands 6 px below the IntersectionObserver detection band (measured 492 vs band bottom 486 — inherited from the approved prototype B, not a port regression), so the last link never activated at the page bottom. The owner chose the guard (b) over leaving it (a) or redesigning (c). **After**: shipped in `eca7103`; verified on live at 1920 + 390×844 — bottom of page activates #links, no visual change.

## 18. Rollback = `.nojekyll` + Pages-source flip (PUT); Meta debugger dropped

**Choice**: keep the v1 `index.html` at the repo root + add a root `.nojekyll`, making rollback a single API call (flip Pages source to `legacy`); record that the Pages update endpoint is **PUT-only** (`PATCH` → misleading 404). **Alternative**: delete the v1 files (irreversible); a git-revert-based rollback (reverting the v2 commits breaks the Astro workflow build, so the site keeps serving the last deploy — revert does NOT roll back serving). **Why**: a one-call, no-dark-window rollback is real insurance for a public site; the PUT-vs-PATCH 404 cost several rounds of misdiagnosis and is worth recording. **After**: both directions dry-tested via API; the `.nojekyll` push triggered only the workflow (legacy build stopped). The Meta Sharing Debugger check was **dropped** — the owner has no Facebook account and does not care for Facebook (12-12); the og:image is instead verified by served bytes + live-DOM meta.

---

*This file is a narrative record (v1 phase 5, 2026-12-11; v2 decisions 13–18 appended 2026-12-12). New decisions append here or land in the private `DECISIONS-INBOX.md` — whichever recording is closest to the change.*
