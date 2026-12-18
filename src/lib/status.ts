// Semantic status mapping (owner-approved, 2026-12-11). Moved from
// ProjectCard.astro in the v4 display-first restructure (PLAN-V4 P1) so the
// homepage moments and the /projects/<slug> detail pages share one implementation.
// First-occurrence keyword scan of the status string decides ok/warn/err.
// Position wins, so "v1 complete — alpha-0.0.3" reads ok ("complete" precedes
// "alpha"). \b guards keep substrings ("delivery" ~ "live") from firing.
export type StatusKind = "ok" | "warn" | "err";

const STATUS_KINDS: Array<[RegExp, StatusKind]> = [
  [/archived|deprecated|discontinued|dead|broken|abandoned/, "err"],
  [/\balpha|\bbeta|\bwip|\bpending|\bphase|draft|in.progress|\bplanned/, "warn"],
  [/\bcomplete|\bshipped|\blive|\bpublic|\bactive|\breleased|\bstable/, "ok"],
];

export function statusKind(s: string): StatusKind {
  const t = s.toLowerCase();
  let best = Infinity;
  let kind: StatusKind = "ok";
  for (const [re, k] of STATUS_KINDS) {
    const m = re.exec(t);
    if (m && m.index < best) { best = m.index; kind = k; }
  }
  return kind;
}