# House View — proposed research methodology

**Purpose:** find durable economic value across the five-layer AI stack before it becomes consensus, and change our minds when the evidence warrants it. This is a proposed research operating discipline, not a change to the current house thesis, a recommendation to trade, or a request to change any scheduled job.

## 1. Keep the map; remove the directional bias

The five layers (physical, chips, infrastructure owners, models, applications) are an industrial dependency map, not a ranking of investment attractiveness. Keep the existing sublayers and primary/cross-tag discipline. Leave boxes empty when there is no evidence.

Proposed working hypothesis:

> Value migrates toward scarce, defensible and monetizable assets across the stack. AI can commoditize some of these assets while increasing the value of others. Find the migration before expectations reflect it.

Treat the current lower-stack tilt as a hypothesis with alternatives, not an instruction to find confirming evidence. Software implementation can become cheap while proprietary data, distribution, workflow ownership, trusted authority, regulatory approvals, switching costs or network effects remain valuable. Conversely, physical assets can be scarce but earn poor returns because of regulation, leverage, capital intensity or supply expansion.

Keep the existing toll-versus-shortage test. Extend it: who owns the scarce asset, who pays, what prevents entry or substitution, who retains the incremental economics, and for how long? Separate rising content per system (complexity) from temporary scarcity (capacity).

## 2. Require an economic causal chain

For a material thesis update, explicitly connect:

    end-user willingness to pay / measurable ROI
      -> useful work demanded
      -> inference and training resources required
      -> utilization of installed capacity
      -> orders and realized prices
      -> operating profit and cash conversion
      -> return on incremental invested capital
      -> shareholder value (conditional on entry valuation)

Capabilities flow up the layers; money and economic demand ultimately flow down. Financing may bridge timing but cannot substitute indefinitely for end-user economics. Avoid summing intra-stack revenue as if it were independent final demand. Keep a separate view of external demand versus transactions among labs, clouds, suppliers and their investors.

Distinguish these drivers:

- Organic demand, supply restrictions, inventory stocking/double orders and financing-driven demand can all produce rising rental prices or backlogs. A price or order statistic alone cannot identify the cause.
- Requested / reserved / contracted / funded / installed / energized / accepted / utilized / billed capacity are different stages. Do not equate announcements with revenue or utilization.
- Backlog, take-or-pay and deposits improve visibility only to the extent that counterparties are solvent, obligations enforceable, and deliveries economically usable. Check cancellation clauses, financing, customer concentration and the cash conversion cycle.
- Getting paid first can reduce near-term credit exposure, not eliminate long-term exposure to the downstream capex cycle.
- Strong operating data do not establish that a selloff was forced liquidation. Keep operating and market explanations separate; seek positioning, flows, leverage or other direct evidence before attributing price action.

## 3. Track technological efficiency as a first-class driver

In every research cycle, search for developments that might reduce or increase the physical resources needed for a quality-adjusted completed task. These are as important as supply-chain constraints.

Track useful AI work separately from token counts, GPU-hours, power and spending. For a fixed workload mix and quality target:

    GPU-hours ~= useful work / useful work per GPU-hour
    energy ~= GPU-hours * energy per GPU-hour + other system energy
    provider revenue ~= billable units * realized unit price

These are simplified relationships, not forecasts. Account separately for training, changing task complexity, quality, concurrency, utilization, caching, failed attempts, and non-GPU accelerators. Cheaper inference may expand usage; the size of that response is uncertain. Neither assume Jevons' paradox will fully offset efficiency nor assume efficiency mechanically destroys demand.

Look for material changes in cost per successful task, latency at equivalent quality, memory hierarchy, custom silicon, serving/scheduling, model compression, agent reliability, software-assisted chip design, and power/cooling efficiency. Include biotech and robotics where physical experimentation, validation, integration, or regulation may become the new bottleneck.

Prefer independent or production benchmarks with comparable workload, quality, throughput, hardware, precision, utilization and cost assumptions. Vendor demonstrations and research prototypes are leads, not verified production economics.

## 4. Evaluate each mechanism on distinct axes

Do not collapse these into one heat score or treat favorable demand as an investment conclusion.

| Axis | Question | Example evidence |
| --- | --- | --- |
| Structural demand | Is demand expanding for economically useful output? | Retention, paid usage, end-user ROI, utilized capacity |
| Supply elasticity | How quickly can supply respond or be substituted? | Qualified capacity, lead times, entry costs, alternative technology |
| Value capture | Who retains pricing power and why? | Realized prices, gross margin, contracts, switching costs, regulation |
| Capital efficiency | Does growth generate attractive incremental cash returns? | Capex, working capital, depreciation, incremental ROIC, FCF |
| Financing resilience | What happens when credit tightens? | Debt maturity, counterparties, guarantees, funding conditions |

Use qualitative directions (improving / deteriorating / mixed / unknown) with a reason and evidence reference. Do not fabricate numeric scores. Keep current scarcity separate from expected durability (near term vs 3–10 years).

At company level, add valuation as a separate gate: reverse-engineer the growth, margins, capital requirements and competitive position implied by the market price. A strong mechanism is not necessarily a good stock at today's price. Assess portfolio overlap and correlated exposures only when private portfolio context is available and appropriate; never publish it.

## 5. Evidence and anti-confirmation discipline

Each material claim should have a source that actually supports it, a publication date and an observation period where known. Prefer primary filings, regulator records, customer disclosures, technical papers and original data. Preserve relevant units, denominators, scope and whether a figure is reported, calculated or estimated. Public sanitization may remove private details, not the information needed to understand an economic claim.

- Separate **reported fact**, **inference**, and **unknown**. An attributed report is not an independently established fact.
- Source existence is not claim verification. Record whether the relevant passage was read and supports the claim, partially supports it, contradicts it, or is unavailable. Use a short excerpt or locator when appropriate; do not invent links, timestamps or claims.
- Verify material corporate events against authoritative disclosures when possible. If primary access is unavailable, lower confidence and avoid treating the claim as established.
- Trace syndicated stories back to their original source; multiple articles quoting the same report are one evidence family, not independent corroboration.
- Search for disconfirming evidence in the same mechanism, geography and period. State the strongest alternative explanation and what would distinguish it from the house view.
- Do not let a single platform's token mix, a single supplier's backlog, or a single geography stand in for the whole market.
- Allow no material update. Repeated evidence for the same mechanism is not automatically a new thesis. Avoid quota-filling, forced ticker discovery and narrative churn.

Confidence refers to the strength of the evidence for the specific claim, not conviction in the overall story. A low-confidence lead can be useful but should not silently strengthen a high-confidence house thesis.

## 6. Maintain a living thesis ledger

For each material thesis, maintain a stable ID and a dated record, preferably structured in the source archive rather than hardcoded in the renderer:

    id
    claim
    mechanism / layer IDs
    time horizon
    current status: strengthened | weakened | unchanged | unresolved
    confidence: low | medium | high (with rationale)
    supporting evidence IDs
    contradictory evidence IDs
    competing explanations
    falsification / review conditions
    next observable test (metric, source, expected date if known)
    last reviewed
    change since previous version (including no change)

Write review conditions before the event; a breached condition triggers review, not an automatic trade. Define measurable conditions where possible, without inventing precision. Track whether predicted observations actually occurred. Keep misses and corrections, not just successes.

On every publishing cycle:

1. Link new signals to existing thesis IDs or explain why a new thesis is necessary.
2. Determine whether the evidence changes the claim, confidence, scope, horizon, or nothing. A weakening signal should not be buried in a feed without review of the affected thesis.
3. Reconcile the current scoreboard, house summary, bottleneck markers and strongest counter-view with the ledger. If an overview remains unchanged, record the review date and reason.
4. Preserve old versions and original messages; append corrections and revisions rather than silently rewriting history.
5. Expose both coverage-through and last-thesis-reviewed dates. Do not imply that feed freshness proves thesis freshness.

A future implementation should make the archive/ledger the source of truth for summary text, heat, bottleneck flags and version links. Avoid parallel hand-maintained values in JS. Preserve the existing public/private boundaries; never publish private notes, holdings, triggers or credentials.

## 7. Examples from the current archive: practice changing the conclusion

These are critiques of the published reasoning, not independent verification of every underlying fact. Use the existing message IDs to revisit original sources.

| Archive example | What to keep | What to improve |
| --- | --- | --- |
| `brief-2026-11-22` and `brief-2026-11-28` | Distinction between operating data and equity prices; later credit caveat | Rising rents do not identify organic demand. Replace categorical forced-selling diagnosis with competing hypotheses; test term versus spot curves, utilization, credit and customer mix. |
| `scout-2026-11-22-openrouter` and `thinkers-2026-11-30` | Token volume, price and cache are distinct | Do not infer falling model profitability from falling token prices. Compare price versus cost per successful task, spend by cohort, cache economics and direct enterprise usage. Review downstream demand for infrastructure. |
| `scout-2026-11-24-transformers` and `thinkers-2026-11-23` | Tightness can be product-specific; physical toll has a regulator | Test realized margins, supply adds, rate/auction rules, contractual protections and alternative locations. Local scarcity is not global pricing power. |
| `scout-2026-11-27-fcbga-tools` and `scout-2026-11-29-pcb-bookings` | Upstream equipment constraints and grade-specific shortages | Distinguish certain equipment from industry-wide capacity. Check lead-time normalization, cancellations, qualification and double-ordering before extrapolating. |
| `scout-2026-11-26-dram` and `scout-2026-11-28-ssd-gpu-memory` | Memory segments and workloads differ | Separate near-term commodity price cycle from long-term architectural changes. SSD proof of concept is not production adoption; require latency, endurance, economics and qualification evidence. |
| `scout-2026-11-30-ai-drug-discovery-compute-cost` | Wet-lab/clinical bottlenecks can matter more than compute | One company's cost mix cannot establish sector-wide GPU demand. Check clinical outcomes, partner economics, data exclusivity and generalizability. Treat L5 as a live search area. |
| `brief-2026-11-30` | AI credit and capital commitments matter | Distinguish contingent guarantees from funded debt and avoid double-counting interconnected commitments. Track actual drawdowns, counterparties, maturities and end-customer cash generation. |

## 8. Evaluation and implementation priorities

The reviewed v2 branch has an archive through 30 November, but the consolidated house thesis/counter-view were dated 23 November and most scoreboard entries 22–23 November. This is a review-gap signal, not proof that the thesis must change. The hardcoded overview/flags in `js/data.js` make synchronization fragile. Existing tests primarily establish presentation, privacy and structural validity, not analytical correctness.

Suggested order:

1. Adopt the research discipline and check recent conclusions against it (no need to rebuild the site).
2. Add structured thesis/evidence links and record review outcomes; migrate existing overview values from hardcoded JS to authoritative data.
3. Add deterministic tests for dangling IDs, invalid/contradictory status fields, stale/unreviewed material signals, inconsistent overview/ledger dates, and preserved history. Do not require a thesis change simply because the feed advanced.
4. Add a small human-reviewed research evaluation set with past claims, primary sources, ambiguous evidence and known counterexamples. Evaluate claim support, source independence, appropriate uncertainty, causal alternatives and whether the agent updates or holds the thesis appropriately. Include cases where the right answer is no signal. Use an independent reviewer where practical; an LLM judge alone is not ground truth.
5. Periodically review prior forecasts and falsification conditions using the information available at the time. Record calibration and misses without hindsight. Consider a shadow research comparison against a simpler baseline before claiming alpha.

Do not modify historical research, silently change a published position, deploy, place trades, or change schedules as a side effect of this proposal. Changes to live research instructions and publishing behavior should be deliberate and reviewed.
