# Does sharing a prior version reduce the bytes an agent needs?

**One measured, reproducible baseline; not a new compression algorithm.** On a real source revision in this repository, a receiver that already had the exact three previous files could reconstruct all three changed files byte-for-byte from an ordinary unified diff. For a cold receiver, acquiring the previous version made this approach larger than sending the current files directly.

Experiment on 2026-12-26: [prior revision](https://github.com/robertwmccarty/Constraint-First-Intelligence/commit/f184d0373f6be9bcddcb399e71b8c5b80920982a) → [current revision](https://github.com/robertwmccarty/Constraint-First-Intelligence/commit/783115190ee4ff84bc7da1c1d47fc761832401a3). Same three paths; same required output; full content is the oracle.

| Application payload | Bytes |
|---|---:|
| Current files as JSON, gzip | 1792 |
| Prior-conditioned unified diff as JSON, gzip | 1596 |
| Old files plus diff, each gzipped | 2906 |

Warm receiver: **10.94% fewer bytes**. Cold receiver: **62.17% more bytes**. Both reconstruct the same files; hashes and byte comparisons were checked on all three. This is one project-run case, not independent replication, actual model accuracy, tokens, network wire bytes, or a latency benchmark.

## Reproduce the baseline

[Measurement source](./versioned-transfer-baseline.py) · [Original result JSON](./versioned-transfer-baseline.json)

Run with Python 3 and the system `patch` command on a machine with read access to the two pinned public GitHub revisions. No API key, package installation, or model required. The script fetches only the fixed commit and its changed file versions, puts the prior files into a temporary directory, applies the published patch with fuzz disabled, and compares hashes and exact bytes. Inspect the source before running; do not substitute an untrusted repository or patch. The public API rate limit and compression runtime may affect reproduction.

## What this means for agent handoffs

If the receiver has independently verified the exact prior version, a compact update can help. If it does not, the cost of obtaining and validating the prior state belongs in the comparison. If the prior digest is wrong or unknown, do not silently assume equivalence. A semantic memory representation also needs to preserve the ability to answer unforeseen future questions; byte-exact transfer is only one conservative baseline.

The next comparison should include plain full-state compression, versioned deltas, and a source-linked evidence index, with separately frozen future questions, accuracy/abstentions, retrieval and verification cost. The recorded local decode times used asymmetric I/O and do not support a speed claim.

See also [the public evidence and verification guide](https://www.linkedais.com/guides/verify-ai-engineering-claim) for checking the underlying claims rather than relying on a green result label.

## Follow-up: six consecutive real revisions (2026-12-26)

A one-change example is not a distribution of workloads. We repeated exact reconstruction for six consecutive first-parent changes ending at the original pinned revision, including two newly added files and four changes with an existing base (eight changed files in total). Four intentionally stale bases were rejected before application. All eight reconstructed files matched public source bytes.

| Policy | Aggregate application bytes |
|---|---:|
| Full current files, gzip | 8,008 |
| Ordinary delta envelopes, all warm, no negotiation | 6,912 |
| Choose smaller full/delta on exact-base hits, charge a 75-byte request on every warm transfer | 7,273 |
| Send full on all misses, charge a 13-byte request per transfer | 8,086 |

Even with all exact bases available, negotiated transfer was smaller on only **three of six changes**. Aggregated savings were **9.18% warm** and the all-cold case cost **0.97% extra**. If one assumes the same exact-base hit probability across these six changes, the modeled break-even is about 9.6% before other overhead. That is an arithmetic scenario, not an observed cache hit rate.

The test explicitly charges the bytes of a simple JSON request carrying a 64-character manifest digest on a hit or `null` on a miss. A receiver without the exact prior gets full state, and a warm receiver can also choose full state when smaller. This is modeled application framing, not an implemented network protocol, HTTP wire measurement, latency or model-token benchmark. It does not charge the cost of maintaining, hashing, storing or verifying the prior in a real system, and six changes in one project do not establish general savings.

[Follow-up reproduction script](./versioned-transfer-series.py) · [Per-revision results](./versioned-transfer-series.json). Same Python/system-patch requirements; exact pinned public commits only. This result narrows the baseline before testing retained answers to unforeseen questions.
