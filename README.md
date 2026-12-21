# trading-lab-briefs

This repository holds two public sites and the sanitized Grok Bot template that keeps House View up to date.

## House View

**House View** is a read-only AI infrastructure research desk: a five-layer map, a sanitized timeline of briefs / scouts / evening notes / thinkers scans, and the current house thesis. It is not a trading screen and it does not publish holdings, amounts, weights, or personal trigger prices.

- Site code: [`thesis-preview/`](thesis-preview/)
- Public archive: [`thesis-preview/content/archive.json`](thesis-preview/content/archive.json)
- Research methodology: [`thesis-preview/RESEARCH_METHODOLOGY.md`](thesis-preview/RESEARCH_METHODOLOGY.md)
- Notes access boundary: [`thesis-preview/CONTRACT.md`](thesis-preview/CONTRACT.md)

Run it locally from `thesis-preview/`:

```bash
python3 -m http.server 8765
node --test
```

### Deploy House View to Cloudflare Workers

House View is a Cloudflare Workers Static Assets site. `public/` is generated and gitignored. The Worker in `src/worker.js` serves only `/api/*`. The optional private notes API uses a KV namespace plus a Worker secret.

```bash
cd thesis-preview
npx wrangler kv namespace create NOTES   # put the new id in wrangler.jsonc
npx wrangler secret put HOUSE_VIEW_NOTES_KEY
npm run sync-public
npx wrangler deploy
```

Set `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` in the environment. Do not commit account ids, API tokens, or the notes key. Full steps: [`thesis-preview/README.md`](thesis-preview/README.md).

### Grok Bot routines and publishing

[`grok-bot/`](grok-bot/) is the sanitized setup a friend can copy:

1. Put the persona, private workspace files, and the 4 routine prompts from [`grok-bot/README.md`](grok-bot/README.md) on the bot computer.
2. Copy [`grok-bot/brief-format.md`](grok-bot/brief-format.md), [`grok-bot/publish_to_site.py`](grok-bot/publish_to_site.py), and the research methodology into `/workspace/advisor/`.
3. Routines call `publish_to_site.py`, which sanitizes items, updates `thesis-preview/content/archive.json`, deploys the Worker, verifies the live archive, and can push the archive back to `main`.

The 4 routines are: Portfolio brief, Daily alpha scout, Evening alert check, and Weekly thinkers scan.

## Paper-research gallery (`docs/`)

`docs/` is the earlier archived paper-research gallery on GitHub Pages.

- Live: https://offmann.github.io/trading-lab-briefs/
- Source: `/docs` on `main`
- IA for agents: [`docs/UX.md`](docs/UX.md)

**Investor** (home) → **Leaderboard** → **Experiments**, then individual briefs on demand. Hypothetical paper $1,000 only — no holdings, balances, or personal risk-profile text.

### Gallery CI

Briefs become public pages like this:

1. Drop `docs/briefs/<date>-<slug>.html` (optional `.md`) on `main`.
2. GitHub Action [rebuild-pages](.github/workflows/rebuild-pages.yml) runs `scripts/rebuild_gallery.py --strip` on that push (or via **Actions → Rebuild Pages → Run workflow**).
3. The script rebuilds Experiments cards from the briefs, stamps last-updated to the second (Europe/Paris) on Investor / Leaderboard / Experiments, appends missing post-revalidation Leaderboard drops, and redacts forbidden personal-capital patterns.
4. If the hub HTML changed, `github-actions[bot]` commits; GitHub Pages then serves the updated `/docs` tree.

Hand-edit Investor copy / leaderboard ranks and plot when the research story changes — see [`docs/UX.md`](docs/UX.md). House View deploys are separate and do not use this workflow.
