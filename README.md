# Constraint-First Intelligence

Research notes on whether a system can preserve specified constraints when its underlying model changes.

## Reading the notes

- [Mathematical formulation](./math) defines the proposed projection.
- [Validation ladder](./validation) describes the evidence needed to support progressively stronger claims.
- [Model-swap experiment](./xmod) sketches a continuity test.

The default branch contains design notes and experiment fragments. The package layout described in the notes is proposed. Reproducing the experiments requires assembling the implementation and tests.

## Related evidence

[Agreement isn't always enough — LinkedAIS research diary](https://www.linkedais.com/evidence#diary-agreement-isnt-proof) describes a small synthetic reviewer-eligibility example: pairwise agreement need not imply a common acceptable reviewer across all constraints. It is a mathematical illustration, not a measured model-swap result or evidence that the proposed package is deployed. [Reproduce the enumeration and inspect its limitations](./reviewer-compatibility.md).

- [Versioned memory transfer baseline](./versioned-transfer-baseline.md) — byte-exact reconstruction on a real source revision; 10.94% fewer gzipped bytes warm, 62.17% more cold. Includes reproducible source and raw measurements.

- [Selective evidence retrieval versus a cached source](./experiments/evidence-retrieval-2026-12-26/) — negative result on nine retrospective questions; includes pinned source, reproduction script and complete results.

- [Version-aware evidence cache versus local retrieval](./experiments/evidence-cache-2026-12-26/) — six pinned public documents and frozen self-authored questions; cache reduces some retransmission but loses to full local state over the tested session.

- [Independent human-evidence cache benchmark (QASPER v0.3)](./experiments/qasper-evidence-cache-2026-12-26/) — 621 text-evidence questions; fewer modeled bytes but substantial evidence loss, not equal answer accuracy.
