# Frozen evidence and receiver-side compression on real QASPER papers

**Reproducible experiment | 2026-12-29 | Negative results included**

What happens when a compact agent handoff discards details before the next question is known? Can a lossless receiver-side baseline beat ordinary deduplication and transfer less while preserving the exact state?

Sources: [AllenAI QASPER](https://huggingface.co/datasets/allenai/qasper), [validation parquet, immutable revision](https://huggingface.co/datasets/allenai/qasper/tree/06806e4608976fc2fac0a090ac425d5b2b29caf4/qasper/validation), CC BY 4.0. Source SHA-256 `089781b91c337d348dd9e8b57cc8adc100ed2d9cab84a6127402bcccf1559222`. The public corpus itself is not redistributed here. No paid model or API call was made.

## Findings

| Test | Actual result | Limit |
|---|---|---|
| Gold-label audit | 590 of 945 answerable questions have no free-form gold; extractive and yes/no handling recovers all 945 | Not model accuracy |
| Frozen retrieval, 16 KB serialized bytes, 5-question amortization, 80% target overlap | Strong BM25 246/288 complete native evidence sets; full exact representation 222/288; selective constraint filtering 204/288 | Lossy encoding loses; evidence coverage is not answer accuracy |
| Lossless receiver-derived dictionary vs exact dedup + ordinary DEFLATE | 14.4%, 16.5%, 20.3%, 24.7% aggregate byte reductions at target overlap 0%, 20%, 50%, 80% | Conventional compression, not a new algorithm or measured model savings |
| Integrity | 1,124/1,124 complete ordered source unions equal original; 1,124/1,124 stale-cache and 1,124/1,124 missing-cache tests reject | Offline packet exercise, no live agent handoff |

## Run it

Requires Python 3 and `pyarrow`; no API keys. Install dependencies only into an environment you control.

For a first-time reproduction, use a fresh local checkout of the exact source revision used for this published experiment. The scripts look for the dataset beside themselves and write the result files into that same directory; use a disposable checkout rather than overwriting your own evidence.

```sh
git clone https://github.com/robertwmccarty/Constraint-First-Intelligence.git cfi-qasper-reproduction
cd cfi-qasper-reproduction
git checkout --detach 1f3b0381b499f3976a4dedb22c1d8cea3f551470
cd experiments/qasper-conditional-receiver-2026-12-29
```

Inspect the three scripts before running the following commands in that directory. The checkout contains the original aggregate JSON reports for comparison; after running, inspect `git diff -- gold-audit.json retrieval-gate-aggregate.json lossless-receiver-integrity.json`. A difference needs investigation (including Python/DEFLATE version), not an automatic dismissal or a claim of replication. Compare the evidence counts and exact-reconstruction/rejection tests separately from compressed byte counts.

```sh
curl -L --fail 'https://huggingface.co/datasets/allenai/qasper/resolve/06806e4608976fc2fac0a090ac425d5b2b29caf4/qasper/validation/0000.parquet' -o qasper-validation-06806e4.parquet
python gold_audit.py
python retrieval_gate.py
python lossless_receiver_integrity.py
```

Each script checks the immutable data hash and emits an aggregate JSON or case records; expected aggregates are stored alongside. The full validation split has 281 papers and 1,005 questions. 75 questions have conflicting answerability annotations. The retrieval comparison uses the 71 papers with at least five distinct questions, first five in native order. 67 of those 355 questions lack a fully exact source-paragraph evidence annotation and are excluded, leaving 288 question pairs. No paper has 20 or 50 questions; we did not invent repetitions. Source representations are frozen before query ranking. B uses an ordinary server-side BM25 index, charging query+selected context bytes, not index computation. C/D charge serialized representation amortized over K plus UTF-8 query/context bytes. D filters sender-only paragraphs to constraint-bearing sentences, retaining the receiver's full text. The additional D_query_only row ignores setup to isolate selection loss. No fallback, conflicting/revoked evidence, model inference or tokenization is included. This is a matched *transport-byte* budget within each stated accounting model, not total compute cost.

The lossless baseline compares actual wire frames on all 281 papers, preserving IDs and sender-only payload; both methods use the identical receiver cache and exact-deduplicate by source ID. Each frame includes a format byte, full receiver-cache and payload SHA-256; conditional DEFLATE also includes the receiver-derived dictionary digest. Decoder reconstructs the entire ordered source union. The 80% overlap control transferred 395,340 baseline bytes vs 297,785 conditional bytes, 278 paper-level wins and three losses. Positional overlap is not a measure of statistical independence. A blind attempted conditional transfer followed by full resend when the cache is absent needs ~75.3% warm hits under this fallback accounting; no real hit rate was measured. Check cache/version before sending, and use the conventional full path on misses.

## Next step

Actual end-to-end held-out model questions with frozen source states, verified cache/version, strong ordinary retrieval and conventional lossless baselines, explicit conflicts/withdrawals, all answer types and independently graded answers/citations. Measure actual tokens, lookup, verification, latency and cost separately. These experiments do not establish greater intelligence, agent adoption or production savings.

[Gold audit](./gold-audit.json) · [Retrieval outcomes](./retrieval-gate-aggregate.json) · [Integrity-tested byte comparison](./lossless-receiver-integrity.json)
