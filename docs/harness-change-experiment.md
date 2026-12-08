# Compare the harness as part of the release

Changing only the model label misses several ways a route changes behavior: tool
definitions, retrieval, context compaction, effort settings and reviewer prompts.
Treat a harness change as a candidate configuration with its own replay record.
Keep the incumbent record intact and state exactly which inputs changed.

## How much evidence survives the margin?

HarnessTax Table 16 reports 72 same-model harness comparisons across three
coding benchmarks. The authors counted a pair when its entire 90% interval
for the success-rate difference fit inside their margin. Tightening that
margin from ten points to five cuts the eligible set from 36 to nine. The
median cost ratio barely moves, from 1.33 to 1.34. Terminal-Bench 2 contributes
eleven comparisons to the wider set and zero to the narrower one.

Choose the tolerated quality loss for the target route before reviewing the
costs. If that route resembles Terminal-Bench 2 and requires the five-point
margin, this table supplies no qualifying pair for it. The dashboard lets a
reader switch between the paper's three margins. The six customer-support
traces in the local replay have their own sample and revert rule. [HarnessTax Table 16](https://arxiv.org/html/2612.05657v1#A2.T16) · [Transcribed margins](harnesstax-sensitivity.csv)

This repository already has useful pieces for the experiment: route fixtures,
recorded responses, effort curves, written verdicts, revert thresholds and result
cards that carry the sha256 of their source decision record plus an unsigned
digest over the card itself. `card --verify` re-checks only the card's own digest;
compare the record hash separately. The recorded effort responses are synthetic
variants, so the bundled curve demonstrates selection mechanics. It does not
measure a provider's current quality, latency or price.

For one real route, freeze task IDs and source snapshots before comparing. Run
the incumbent and candidate on the same cases. Record the full model identifier,
effort, prompt digest, tool schema digest, retrieval settings, environment limits,
attempt budget and raw result refs in an external experiment manifest. The current
decision schema does not carry most of these fields and rejects unknown top-level
keys; keep the manifest alongside the record and leave the validated file
unchanged.

Review which individual tasks changed outcome. An unchanged average can hide a
newly failing customer path. Count retries, reviewer corrections and elapsed time
when estimating cost per accepted task. Re-run a judge on a fixed human-labeled
subset before attributing a small difference to the candidate; the separate
[judge-kappa](https://github.com/AthenaTheOwl/judge-kappa) CLI can check the saved
labels without making model calls.

Set the adoption and revert criteria before inspecting the candidate. The local
replay runner is the execution evidence. An author's summary, a second agent's
agreement and a result-card digest each answer a different question; none alone
establishes that the measured conditions match the proposed deployment.

The smallest useful pilot is one route and one changed harness component. Keep
other settings fixed, inspect every changed task, and hold the release when an
important failure lacks an explanation. Scaling to more routes or harness
components should follow evidence that the first comparison changed a decision.
