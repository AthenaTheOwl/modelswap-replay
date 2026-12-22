# modelswap-replay

A new model release lands and someone wants to point production traffic at it
by Friday. modelswap-replay replays six recorded customer-support requests
against the candidate, finds the judge prefers it on five of six, and stamps a
verdict: defer. Six requests is short of the 70 the route is designed to
sample, and five of six is compatible with a coin (95% interval 44% to 97%).
The record still carries the dated revert rule, written before any swap
goes live.

## Give the incumbent another draft

Open `streamlit run streamlit_app.py` and pick **Compare the paper’s agents**.
On the seven hand-designed comparisons, a team beats the starting single agent
four times. Switch to the tuned agent. All four wins disappear. Now try the
automated survey. Three team scores still lead the tuned agent, and one of the
three intervals crosses zero. The missing ninth pair stays out of the count.

[Table 2, Luyten et al.](https://arxiv.org/html/2612.28759v1) supplies the
[16 rows](docs/agent-comparisons.csv). The [Field Brief recount](https://github.com/AthenaTheOwl/ai-field-brief/blob/d809bf4490f8c3dd1cbc4efce0fffc8f2d0d86da/scripts/replay_w51_comparisons.py)
uses the same transcription. Use these comparisons to choose a control for
your trial. The customer support verdict uses only its own traces.

## What it does

Swapping the model behind a router is a one-line config change and a quiet
afternoon of regret. The new model is cheaper, faster on p95, and slightly
worse at the one route nobody was watching. By the time someone notices, the
old release tag is three deploys back and nobody wrote down what "worse" was
supposed to mean.

modelswap-replay makes the swap go through a gate. It samples recent traffic
for each registered route, replays it against the candidate, scores quality, cost,
and latency against the incumbent, runs a pairwise judge over the qualitative
axes the eval suite misses, and writes each result to a Markdown file with
YAML front matter. That file (the decision record) is the deliverable, not
the verdict it carries. You can review it, validate it against a schema, and
merge it. And it carries a `revert_threshold:` block written before the swap
ships: the quality drop, cost increase, and p95 regression that will pull the
release back, plus the date someone has to look again.

A verdict needs a minimum sample. Below it, the gate defers with
"insufficient sample" whatever the deltas say. The minimum is the route's
`sample.min_sample_count` when set, and otherwise its sample design
(`window_days` x `per_day_n`), never below 30. Each record reports the number
of requests, the minimum, and a 95% Wilson interval around the judge win rate.
[DEC-MSR-001](decisions/DEC-MSR-001-minimum-sample-guard.md) records the
choice and what it changed: both committed fixture records went from `swap` to
`defer`.

The sampler counts each trace ID once per route inside the lookback window.
Re-exporting the same requests leaves the sample and judge counts unchanged.
If two rows disagree about the same trace, the replay reports the ID and stops.

If both models serve the sample for free, the cost change is zero. If the
candidate charges for requests the incumbent served for free, the decision
record shows the dollar increase and stores `null` for the percentage change.
That increase exceeds the route's relative cost limit. A candidate that passes
the sample, quality, and judge checks gets `route-split-at-25%`.

v0.1 is offline only. Two fixture routes (`customer-support` and
`order-triage`) share one registry and one batch replay. Each route keeps its own
decision record; the batch ledger makes partial failures visible. The judge is
recorded and no live model calls occur.

## Try it

Read-only, offline. It parses the committed decision record, ranks the
replayed traces by quality delta, and prints the verdict:

```bash
python -m uv run modelswap show
```

```
model swap gate -- fixture-candidate-v1 -> customer-support
========================================================

verdict        : defer
incumbent      : fixture-incumbent-v1
candidate      : fixture-candidate-v1
sample window  : 2026-06-15..2026-06-17 (6 requests, minimum 70)

deltas (candidate vs incumbent)
  metric                       value
  ----------------------------------
  quality                     +0.053
  cost ratio                  -0.105
  latency p95 (ms)               +30
  judge win-rate                83%
    judged n, 95% CI    5/6, 44%-97%

traces ranked by quality delta
  rank trace              quality    cost usd   lat ms
  ----------------------------------------------------
  1    trace-cs-002        +0.080     -0.0003      -40
  2    trace-cs-005        +0.080     -0.0004      -30
  3    trace-cs-004        +0.070     -0.0004      -35
  4    trace-cs-001        +0.060     -0.0003      -40
  5    trace-cs-006        +0.060     -0.0003      -30
  6    trace-cs-003        -0.030     -0.0002      +30

DEFER: fixture-candidate-v1 on customer-support: insufficient sample: 6 requests, below the minimum of 70.
```

trace-cs-003 is the one that got worse. It's still in the table, at the
bottom, because a swap that hides its one regression isn't a swap you should
trust. The deltas all pass the route's thresholds; the verdict is defer only
because six requests is below the minimum.

## Effort settings and the card

The same model at a different effort setting is a different release: it costs and answers differently. `curve` replays one route at each setting and names the cheapest one that clears the route's own revert thresholds:

```bash
python -m uv run modelswap curve --route customer-support --release fixture-candidate-v1
```

```text
effort curve -- fixture-candidate-v1 -> customer-support (vs fixture-incumbent-v1)
  effort   verdict               quality     cost   p95 ms  judge    n  judge 95% CI
  low      defer                  -0.037   -55.2%     -325    33%    6  10%-70%
  medium   defer                  +0.053   -10.5%      +30    83%    6  44%-97%
  high     defer                  +0.083  +114.8%     +978    83%    6  44%-97%
minimum sample for a non-defer verdict: 70 requests
cheapest setting that clears the revert thresholds: none
```

Every setting defers: each rests on the same six requests. With the minimum
lowered to 6 in the route registry (`sample.min_sample_count: 6`), low holds
on quality, high splits on cost and latency, and medium is the cheapest
setting that swaps. Low saves half the cost and loses the judge. High buys
three hundredths of quality for more than double the spend. The low and high fixtures are synthetic variants of the recorded candidate (`scripts/make_effort_fixtures.py`), so the curve shows the mechanism, not a measurement.

`card` turns a decision record into a shareable result: verdict, deltas, judge summary and revert rule, the sha256 of the record it came from, and a digest over its own canonical JSON. `card --verify` re-checks the digest, so an edited card fails:

```bash
python -m uv run modelswap card --out reports/cards/fixture-candidate-v1-customer-support.json
python -m uv run modelswap card --verify reports/cards/fixture-candidate-v1-customer-support.json
```

## Live demo

The dashboard also exposes a published benchmark sensitivity check. With a
ten-point similarity margin, eleven Terminal-Bench 2 pairs qualify in
HarnessTax. At five points, none qualify. The six local support traces retain
their own decision record. [Comparison data and replay design](docs/harness-change-experiment.md#how-much-evidence-survives-the-margin)

The card-of-record browser is the same decision record as a page you can poke
with the verdict, the quality / cost / latency deltas, and a trace table ranked
by quality delta with a regressions-only filter. It reads the committed record
directly: no network, no secrets.

```bash
python -m uv run --with streamlit streamlit run streamlit_app.py
```

Deploy on Streamlit Cloud: repo `AthenaTheOwl/modelswap-replay`, branch `main`,
main file `streamlit_app.py`.

<!-- live-url: https://share.streamlit.io/... -->

## How it connects

The [harness comparison protocol](docs/harness-change-experiment.md) describes
how to apply the same replay discipline to tool, retrieval, compaction and
reviewer changes. The tooling does not record those components yet, so their
metadata lives in a separate experiment manifest. The protocol names the
per-task evidence to retain and keeps synthetic effort fixtures separate from
measured provider results.

The decision record borrows its shape from the rest of the portfolio, so a
gate here looks like a gate there:

- [trace-to-eval-harness](https://github.com/AthenaTheOwl/trace-to-eval-harness)
  which turns production traces into the eval suite this gate replays against.
- [procurement-negotiation-lab](https://github.com/AthenaTheOwl/procurement-negotiation-lab)
  which is the same written-verdict-with-a-revert-rule discipline, pointed at a
  different decision.

## Run it in full

```bash
python -m pytest -v
python -m cli.main batch-replay \
  --release fixture-candidate-v1 \
  --since 7d \
  --offline \
  --routes tests/fixtures/routes.yaml \
  --recorded-root tests/fixtures/recorded_responses \
  --out-dir decisions/model-swap \
  --report reports/fixture-candidate-v1-batch.jsonl
python -m cli.main replay \
  --route customer-support \
  --release fixture-candidate-v1 \
  --since 7d \
  --offline \
  --routes tests/fixtures/routes.yaml \
  --recorded-root tests/fixtures/recorded_responses \
  --out decisions/model-swap/fixture-candidate-v1-customer-support.md
python scripts/voice_lint.py
python scripts/spec_check.py
python scripts/validate_schemas.py decisions/model-swap/
python scripts/revert_threshold_present.py decisions/model-swap/
```

With uv:

```bash
python -m uv sync
python -m uv run pytest -v
python -m uv run modelswap replay \
  --route customer-support \
  --release fixture-candidate-v1 \
  --since 7d \
  --offline \
  --out decisions/model-swap/fixture-candidate-v1-customer-support.md
```

`revert_threshold_present.py` fails the record that ships without a revert
rule. The gate refuses to let a swap go out undated.

## Layout

```text
modelswap_replay/   cli, model, scoring, rendering
cli/main.py         the replay entrypoint
src/                sampler, replay, score, decide, render, models
config/routes.yaml  the two-route registry
schemas/            decision-record + route schemas
decisions/model-swap/  one checked-in record per route
reports/            the batch ledger, the card, and a v0.1 per-route JSONL that no command regenerates
specs/  tests/
```

## Scope

Offline replay over two fixture routes, with single-route and batch entrypoints, a
fixture-backed judge, and recorded responses. No router changes and no live model
calls. Adding production traffic capture is intentionally outside v0.1.

## License

MIT. See `LICENSE`.
