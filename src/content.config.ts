import { defineCollection, z } from 'astro:content';
import { readFileSync } from 'node:fs';

// Typed content-collection loader over the COMMITTED projects.json (v2-D1).
// The build_cards.py -> projects.json contract is unchanged: the same file the
// v1 site fetched client-side is now consumed at build time, validated by
// schema — a malformed card fails the build (grounding gate). Loader returns
// the record form (id -> card) per astro's LoaderConstraint
// (dist/content/config.d.ts: Record<string, Omit<TData,'id'> & {id?}>).
const projects = defineCollection({
  loader: () => {
    const raw = readFileSync(new URL('../projects.json', import.meta.url), 'utf8');
    const cards = JSON.parse(raw) as Array<Record<string, unknown> & { id: string }>;
    return Object.fromEntries(cards.map((c) => [c.id, c]));
  },
  schema: z.object({
    id: z.string(),
    name: z.string(),
    tagline: z.string(),
    status: z.string(),
    stack: z.array(z.string()),
    repo: z.string(),
    deepdive: z.string().optional(),
    highlights: z.array(z.string()),
    topics: z.array(z.string()),
    featured: z.boolean(),
    order: z.number(),
  }),
});

export const collections = { projects };