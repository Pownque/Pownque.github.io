import { defineConfig } from 'astro/config';
import tailwindcss from '@tailwindcss/vite';
import { cp } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('.', import.meta.url));

// URL-preservation hook (PLAN-V2 D.3): the v1 repo-root files keep their served
// URLs in the Astro dist — /projects.json, /assets/*, /docs/* — so both the
// legacy Pages fallback (repo root) and the workflow build (dist/) serve the
// same addresses. The repo layout stays legacy-compatible: projects.json at
// root is the build_cards.py contract (unchanged); nothing is moved.
const copyRootAssets = () => ({
  name: 'copy-root-assets',
  hooks: {
    'astro:build:done': async ({ dir }) => {
      const out = fileURLToPath(dir);
      const jobs = [
        ['projects.json', path.join(out, 'projects.json')],
        ['assets', path.join(out, 'assets')],
        ['docs', path.join(out, 'docs')],
      ];
      for (const [src, dest] of jobs) {
        await cp(path.join(root, src), dest, { recursive: true });
      }
    },
  },
});

export default defineConfig({
  // base stays '/' (user repo at root scope) — PLAN-V2 architecture.
  integrations: [copyRootAssets()],
  // NO DEV TOOLBAR (owner order, 2026-12-26): Astro's dev-mode toolbar was
  // showing on /roadmap; owner: "I dont need these". One-word revert: true.
  devToolbar: { enabled: false },
  vite: {
    plugins: [tailwindcss()],
  },
});