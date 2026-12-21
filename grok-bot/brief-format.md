# Brief format and delivery rules

Phone-first, scannable research notes for the House View desk.

## Format

- No sideways-scrolling tables.
- No paragraphs over 2 lines.
- Max 3–5 short bullets per item (`<= ~20` words each). A later brief may use up to 8 when the live archive already does.
- A required one-line **counter-view** on every item.
- Tag every number `[S]` sourced / `[C]` calculated / `[E]` estimate, with an as-of date and a primary-source link.
- Never invent numbers.
- Label fact vs inference.

## Chat vs site delivery

- **House View website** gets the full brief, scout, evening note, and thinkers summary whenever one is produced.
- **Chat** gets at most **one short macro note per day**: 3-line Sublayer pulse + The one thing + 2–3 portfolio-relevant points + link to the full brief on the site + at most one decision question.
- Scout, evening, and thinkers runs default to **site + files only** and stay silent in chat unless an item is exceptional (large holding, genuine trigger fire, or clear thesis-break that cannot wait).

## Never

- Portfolio value / up-down recaps
- Per-stock performance narration
- Mainstream news recaps without a thesis angle
- Buy/sell orders
- Holdings, invested amounts, portfolio weights, personal trigger prices, or personal risk profile on the public site or in this repo

## Publishing

When a run produces a public item, publish the sanitized copy with:

```bash
python3 /workspace/advisor/publish_to_site.py /workspace/advisor/site-items/items.json
```

Never bypass the privacy check. If nothing is produced, publish nothing.
