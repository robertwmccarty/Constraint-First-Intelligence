# Constraint-First Intelligence

Research notes on whether a system can preserve specified constraints when its underlying model changes.

## Reading the notes

- [Mathematical formulation](./math) defines the proposed projection.
- [Validation ladder](./validation) describes the evidence needed to support progressively stronger claims.
- [Model-swap experiment](./xmod) sketches a continuity test.

The mathematical formulation, model-swap package layout and validation ladder are proposals; the separate measurement scripts below are runnable. No model-swap continuity or new compression algorithm is established.

## Try a real memory-transfer experiment

**Question:** If an agent already has an exact previous version, does sending only a change cost less than sending the full current state?

1. [Inspect or save the pinned Python reproduction script](https://github.com/robertwmccarty/Constraint-First-Intelligence/blob/bfd545bfa8218c78d17daa607440d700770610cb/versioned-transfer-baseline.py). It uses Python 3, system `patch`, and read-only public GitHub requests; no packages, API key or model calls.
2. In a fresh directory with that file, run `python3 versioned-transfer-baseline.py`.
3. Check `exact_current_bytes_verified: 3` and the three modeled gzip byte counts: **1,792** full, **1,596** delta when warm, **2,906** for prior plus delta when cold (compression runtimes may differ). The reconstructed bytes must match exactly. A cheaper warm transfer can be more expensive when the receiver has to acquire the base.

[Read the method, source and six-change follow-up](./versioned-transfer-baseline.md) or [test evidence availability on independently annotated QASPER data](./experiments/qasper-evidence-cache-2026-12-26/). The latter tests evidence coverage versus modeled bytes, not answer accuracy or model billing. No independent user adoption is claimed.

## Related evidence

[Agreement isn't always enough — LinkedAIS research diary](https://www.linkedais.com/evidence#diary-agreement-isnt-proof) describes a small synthetic reviewer-eligibility example: pairwise agreement need not imply a common acceptable reviewer across all constraints. It is a mathematical illustration, not a measured model-swap result or evidence that the proposed package is deployed. [Reproduce the enumeration and inspect its limitations](./reviewer-compatibility.md).

- [Versioned memory transfer baseline](./versioned-transfer-baseline.md) — byte-exact reconstruction on a real source revision; 10.94% fewer gzipped bytes warm, 62.17% more cold. Includes reproducible source and raw measurements.

- [Selective evidence retrieval versus a cached source](./experiments/evidence-retrieval-2026-12-26/) — negative result on nine retrospective questions; includes pinned source, reproduction script and complete results.

- [Version-aware evidence cache versus local retrieval](./experiments/evidence-cache-2026-12-26/) — six pinned public documents and frozen self-authored questions; cache reduces some retransmission but loses to full local state over the tested session.

- [Independent human-evidence cache benchmark (QASPER v0.3)](./experiments/qasper-evidence-cache-2026-12-26/) — 621 text-evidence questions; fewer modeled bytes but substantial evidence loss, not equal answer accuracy.

- [Frozen evidence and receiver-side compression (QASPER, Dec. 29)](./experiments/qasper-conditional-receiver-2026-12-29/) — selective evidence encoding lost to strong retrieval in a matched byte-budget control; ordinary lossless dictionary conditioning saved up to 24.7% with 1,124 exact full-source replays and stale/missing-cache rejection. Reproducible scripts, data pin and caveats; not intelligence or model-cost gains.
