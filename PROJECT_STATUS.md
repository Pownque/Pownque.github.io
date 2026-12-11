# PROJECT_STATUS — portfolio site repo

**Fresh-context resume point.** Snapshot: 2026-12-11 ~20:20 ET. Phases 0–4 of the plan are COMPLETE and verified; phase 5 (these docs) is the last increment. Site live at <https://pownque.github.io>; commit chain in `git log --oneline` (root b96a04d → identity 004e0ea → contact/résumé ae3dddd/703e308/3b1571e → generator 767a3d8 → Comfy-Sunset e464be7/a022d30 → phase 4 1bb522c → phase 5 docs).

## Current state

- **Site**: single-file gilded `index.html` (hero/about/projects/#triage deep dive/links), 4 project cards rendered client-side from committed `projects.json`. Browser-verified desktop + 390×844, zero overflow. Served sha256 == local for every published file.
- **Cards**: `build_cards.py` (stdlib) regenerates `projects.json` from the GitHub API merged with `cards.overrides.json` (overrides win; missing-repo aborts; idempotent; `--check`/`--list`/`--api-base`/`--user`).
- **Deep dive**: eval table (6 metrics, verbatim from the ticket-triage README), dashboard screenshot (`assets/ticket-triage-dashboard.png`), 7-command quickstart — smoke-tested from a clean clone against a scratch DB (engine-free browse; graceful empty states; AI stages live: triage conf 0.90, grounded recommend conf 0.82; `serve` HTTP 200; 183/183 tests ~9.4 s across 7 files).
- **Résumé**: `assets/seth-luksik-resume.pdf` = BNY-crafted public variant (1 page; LinkedIn + portfolio contact; zero email/phone/BNY/Horizons — leak-grep suite passed). Generic PROJECTS variant kept in `D:\AI\job-search\applications\` as fallback.
- **CMG distribution**: signed `.xpi` = GitHub Release **v1.0.0** on `Pownque/cmg-auto-accept` — anonymous download sha256-verified byte-identical to the local signed file; sha published in the release notes.
- **GitHub presence**: 6 public repos (this one, ticket-triage, cmg-auto-accept, subscription-manager, Comfy-Sunset, Pownque profile). Secret scanning + push protection enabled everywhere; commits under the noreply identity.

## Run / verify commands

```bash
python build_cards.py           # regenerate projects.json (needs network to api.github.com)
python build_cards.py --check   # committed file matches generated? exit 0 identical / 1 different
python build_cards.py --list    # public repos + card coverage
# failure path (no writes):
python build_cards.py --api-base https://api.github.invalid   # exit 2, projects.json untouched

# served-vs-local verification (after any push; Pages lag ~40–60 s):
curl -s https://pownque.github.io/index.html -o s1 && sha256sum s1 index.html
curl -s https://pownque.github.io/projects.json -o s2 && sha256sum s2 projects.json

# quickstart smoke (ticket-triage, from a CLEAN clone, scratch DB):
git clone https://github.com/Pownque/ticket-triage.git <scratch-dir>
cd <scratch-dir>
python triage.py init && python triage.py generate && python triage.py kb sync
python triage.py list --search vpn        # engine-free
python triage.py engine-check             # AI stages need the local engine up
python tests/test_phase1.py               # …one file per phase; 183 tests total, ~9 s
```

## Open items

- **Owner manual steps** (no API exists / his call): repo pinning (profile → "Customize your pins"; suggested: this repo, ticket-triage, cmg-auto-accept, subscription-manager, Comfy-Sunset); one click on the LinkedIn link (auto-probe = HTTP 999 bot wall, inconclusive); optional GitHub display-name change.
- **Time-boxed decision**: public résumé = BNY variant "for now" (owner, 12-11 ~17:05 ET — most likely next prospect). Swap = render a different `.md` from `applications/` through the same pipeline + leak greps.
- **v1.1 candidates** (researched, parked in RESEARCH.md §A.4/§C.3): baked demo mode (static sample results, engine-free — top candidate), eval-diff UI, KB-gap worklist, draft replies, SLA/aging countdown, analytics. Hosted backend explicitly deferred (cost/fragility).
- **Comfy-Sunset**: repo README says "no plans to maintain" — card status says "public"; update `cards.overrides.json` if his stance changes.
- **Optional CMG path**: listed 1.0.1 AMO re-upload would create a public one-click page (needs another review pass) — parked per the 12-07 distribution decision.
- **Planned (owner-directed, 12-11): v2 visual/presentation overhaul.** Functionality and grounding are settled; the presentation is due a modernization pass — targets: screen utilization/density, framework options (the zero-dependency choice in docs/DECISIONS.md §1 is a revisitable tradeoff, not a constraint), clean navigable presentation. Known gaps: favicon/og:image social preview, sticky nav/motion polish. The content layer (cards via build_cards.py → projects.json, deep-dive facts, résumé chain, verification method) survives any redesign. Direction + observations: private-workspace DECISIONS-INBOX (v2 entry).

## Pitfalls

- **Never hand-edit `projects.json`** — it's generated. Edit `cards.overrides.json`, then regenerate.
- **state-keeper cron rewrites `D:\AI\experience\STATE.md`** every ~30 min: read immediately before patching; a "could not find a match" on the first try is the cron interfering, not a bad anchor.
- **Browser-harness daemon** occasionally fails restarting with `PermissionError … bu-default.port` (WinError 5): retrying the browser call recovers it (observed twice on 12-11).
- **Pages lag**: served bytes update ~40–60 s after push. A sha mismatch right after pushing means "wait", not "re-push".
- **Line endings**: `.gitattributes` pins LF (`* text=auto eol=lf`). This machine's system git sets `core.autocrlf=true`, so without the pin, fresh clones check out CRLF while `build_cards.py` writes LF (`newline="\n"`) — a false "modified projects.json" diff on every clone (caught by the phase-5 cold-start smoke, 2026-12-11). Don't remove the pin; the "LF will be replaced by CRLF" warnings go away with it.
- **`test_phase6.py` never existed** (local == full history == remote): the tt README's "…through test_phase8.py" is a range description over phases 1–5, 7, 8. Nothing missing.
- **AI-stage commands hit the single-slot local engine** (localhost:8080): run `engine-check` first; requests queue behind any active session; never touch the 768 MiB RAM floor.
- **Résumé renders**: run the leak-grep suite (email / phone / BNY / Horizons / internal checklist = 0 hits) after EVERY render, before publishing. BNY provenance lives only in the renderer-skipped blockquote/footer of the local `.md`.
- **subscription-manager (related repo)**: `subscriptions.db` holds real data — never committed (`.gitignore` + staged-exclusion assertion). Re-assert before any subs commit.
- **Repo pinning has no API** (GraphQL: no `pinRepository`; REST: 404) — profile UI only, owner does it.
- **Credentials**: gh token lives in the Windows keyring; never print it or embed it in remote URLs.

## Truth map

| Thing | Source of truth | Rule |
|---|---|---|
| Site content | `index.html` | Edit directly; single file; push → live |
| Card copy (tagline/status/highlights/order) | `cards.overrides.json` | Hand-written fields win over API metadata |
| Card data the site reads | `projects.json` | GENERATED — regenerate, never edit |
| Card facts (repo URLs/topics/descriptions) | GitHub API via `build_cards.py` | Grounded at build time; missing repo = abort |
| Résumé PDF | `assets/seth-luksik-resume.pdf` | Copy — rebuild via the job-search chain (README §Résumé) |
| Résumé content | `D:\AI\job-search\applications\bny-public-variant.md` | Public variant; core resume + send-ready originals never edited |
| Deep-dive numbers | ticket-triage repo README eval table | Verbatim; re-smoke after any tt change |
| Execution + decision log | `D:\AI\portfolio-site\DECISIONS-INBOX.md` (private) | Append-only |
| Phase gates / acceptance | `D:\AI\portfolio-site\PLAN.md` (private) | Phases 0–5 all complete 12-11 |
| Research + sources | `D:\AI\portfolio-site\RESEARCH.md` (private) | 25 cited sources; v1.1 backlog lives in §A.4/§C.3 |
| Profile README | `D:\AI\portfolio-site\profile-readme\README.md` (private) → repo `Pownque/Pownque` | Edit source, push that repo |
