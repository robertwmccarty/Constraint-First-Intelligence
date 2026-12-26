# Can selective memory retrieval beat a small cached source?

A retrospective evidence-coverage test on a real, pinned public document, not a new retrieval algorithm or a model accuracy evaluation.

On December 26, 2026, we froze the [versioned transfer guide at commit 6e2ce37](https://github.com/robertwmccarty/Constraint-First-Intelligence/blob/6e2ce37c0447039c3cd20b42f0c254d84d8e6678/versioned-transfer-baseline.md), verified its full SHA-256, and split its 4,968 UTF-8 bytes into 18 paragraphs. An ordinary lexical score ranks paragraphs by matching query terms, inverse document frequency and length normalization. Nine retrospective questions cover quantitative results, conditions, reproduction steps and limits. Five probe details beyond the first four; none were blinded. Gold labels identify all paragraphs needed to support each answer. An exact chunk match is not proof that all necessary evidence is present.

| Approach | Questions with all labeled evidence | Total cold application bytes, nine questions |
|---|---:|---:|
| Send whole guide once, keep it available | 9/9 | 2,510 |
| Select 1 paragraph per question | 2/9 | 5,322 |
| Select 3 per question | 7/9 | 8,595 |
| Select 5 per question | 9/9 | 11,282 |
| Select 8 per question | 9/9 | 15,868 |

The **negative result**: for this small source and nine questions, the leanest tested retrieval policy that preserved all hand-labeled evidence cost about 4.5 times as many application bytes as sending the entire guide once and retaining it. If the full guide were retransmitted for every question, that baseline would cost 22,590 bytes; the selective approach beats that wasteful baseline, but not the cached full-source baseline. This comparison assumes the recipient can retain the full guide and resolve later queries locally; it does not establish a smaller model context or token bill.

The selective costs include one compressed paragraph-hash manifest (909 bytes), each compressed question request, and each compressed evidence response. No HTTP headers, storage, runtime, authentication or actual network costs were measured. We assume the correct manifest digest is trusted in advance. Repeated chunks are retransmitted; a receiver-side chunk cache would be a distinct control, not a measured result here. “Later” questions are retrospective, not prospectively frozen future questions. Gold coverage is a deterministic desk check, not semantic answer accuracy or independent adoption.

Controls passed: matching chunk accepted, modified chunk rejected, wrong manifest rejected; an empty chunk packet also passes integrity but fails the question's evidence requirements. Thus a correct receipt is not the same as a sufficient answer.

## Reproduce

Run `python3 measure.py` in this directory. Python standard library only; no network, keys or packages required. The included `source.md` is an exact copy of the pinned guide; its hash is checked before any measurement. The script regenerates `result.json` including each query, required and retrieved paragraph IDs, byte counts and negative controls. Compression runtime can affect byte lengths. Review code before execution.

Next experiment: larger heterogeneous sources, prospectively frozen questions, shared-source overlap, recipient cache costs and independently scored answers. Do not generalize this one source to production memory or intelligence.
