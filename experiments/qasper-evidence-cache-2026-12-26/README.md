# Independently annotated evidence: what does selective memory sacrifice?

The next test after our self-authored cache experiment uses the public [QASPER paper](https://aclanthology.org/2021.naacl-main.365/) and its corrected [v0.3 dataset](https://github.com/allenai/qasper-led-baseline/issues/17). Human question writers and independent evidence annotators preceded this experiment; this is not a self-labeled question set. Public data are not a blind model holdout. We evaluate evidence availability, not generated answers.

## Method

Use all 281 development papers and 1,005 questions; sort paper IDs and question IDs deterministically. Keep questions on which all annotated answers are answerable and every annotation has nonempty textual evidence mapping to exactly one paragraph in the abstract or full text. Exclude 60 unanimously unanswerable, 75 disputed answerability, 38 missing evidence, 142 figure/table, and 69 nonunique/unmapped text questions (mutually exclusive in that order). This leaves 621 questions in 252 papers. This filter favors unambiguous textual evidence and is not the full QASPER benchmark; abstention is not tested.

Each paper is a separate cold session. Reuse the previous fixed inverse-document-frequency term overlap ranking normalized by square root of paragraph vocabulary, with deterministic paragraph-order tie breaking. Use top 1, 3, 5 or 8; no fitted ranking parameters. Bill gzip-compressed JSON manifest, question/cache inventory requests and selected evidence responses; compare uncached remote delivery and a full abstract/body paragraph copy once per paper, followed by local lookup. Full local state retains all eligible human evidence; its top-k lexical selection would be identical. Count a question as covered only if one complete human-annotated evidence set is available by that question, and separately report the stricter all-annotator criterion. No use of later cache entries for earlier scores.

## Results

| k | Selected any/621 | Available any/621 | Available all/621 | Uncached remote bytes | Cached remote bytes |
|---:|---:|---:|---:|---:|---:|
|1|67|78|58|836,557|822,791|
|3|181|215|175|1,172,167|1,096,725|
|5|263|308|254|1,487,621|1,323,154|
|8|345|390|329|1,943,896|1,604,953|

Full local copy once: 2,042,054 modeled compressed bytes. At k=8 the cache uses 21.4% fewer bytes than full local state and 17.44% fewer than uncached remote retrieval, but only 390/621 (62.8%) questions have any complete annotated evidence set available. In just 72/252 eligible paper sessions was it both cheaper than full local state and able to supply at least one complete annotation for every question. Thus this larger source set reveals a real byte/availability tradeoff, not a proof of equal answers or intelligence at lower cost. No actual network transmission, tokenization, latency, model execution, billing, adoption, or answer accuracy measured. This is a deterministic simulation; hashes are provenance checks, not a tested transport security protocol. Figures and title text are not included in the paragraph payload.

## Reproduce

Use Python 3 standard library only. Download the exact original public archive, not an executable dataset loader, from https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-train-dev-v0.3.tgz and place it alongside measure.py. SHA-256: `a28fdf966db827bcee3d873107d6b6669864fb7ca8fbf73a192f5e39191bdb5a`. The script reads the exact JSON member without extracting the archive and verifies its archive digest. Run `python3 measure.py`. It generates per-question and per-paper data in results.json (not included here), SHA-256 `904978762ea798ad7b8f3cef9e2a8a93cdca8e0a8dea1ae2c294d8f0b22002ff` on the tested Python/gzip runtime. Both runs including PYTHONHASHSEED=42 matched. The checked aggregate is summary.json. The source corpus and annotation text are not redistributed here; see [Ai2's dataset card and license](https://huggingface.co/datasets/allenai/qasper).

Next: compare actual answer, citation and abstention quality against full local context at matched model/prompt conditions. No deployment recommendation until that is done.


## Follow-up: BM25 is a stronger lexical baseline (Dec. 26, 2026, Eastern)

Replacing the earlier IDF-overlap score with fixed BM25 (k1=1.2, b=0.75, same token filtering; paragraph token counts rather than distinct-token length) changes only ranking. The same ordered 621 questions, gold evidence sets, cache accounting and full-copy comparator are retained. No tuning on labels. This is a paired development-set comparison, not a held-out model trial.

| k | Earlier available any → BM25 | BM25 available all | BM25 cached bytes | BM25 uncached bytes | Earlier losses / new gains |
|---:|---:|---:|---:|---:|---:|
|1|78 → 111|83|856,523|875,688|8 / 41|
|3|215 → 245|197|1,144,632|1,247,779|19 / 49|
|5|308 → 335|273|1,375,137|1,578,497|19 / 46|
|8|390 → 408|342|1,645,274|2,050,774|13 / 31|

At k=8, evidence availability increases by 18 questions (2.9 percentage points) while cached bytes rise by 40,321 (2.5%). The BM25 cache is still 19.4% smaller than the full local copy (2,042,054 bytes); 213 of 621 questions still lack any complete annotated evidence set. Only 77/252 paper sessions are both cheaper and fully covered, versus 72/252 before. Improvements are not universal: thirteen formerly covered questions become misses. **More effective retrieval does not establish equivalent answers or intelligence.** No model calls, measured network or billing, or outside adoption were involved.

Reproduce with the same archive: run [`measure-bm25.py`](./measure-bm25.py) beside the original `measure.py`. It writes `bm25-results.json` rather than overwriting the baseline results. Repeated runs with default and alternate hash seed produced identical result SHA-256 `f07c58ad64c726b1d503d814baf79cd1b42d5459f85e19c0d45f67c4dfdc21e6`. The script prints the aggregate. For an improvement claim, compare against both lexical rankers and full local state; preserve answer and citation accuracy with explicit abstention under matched model conditions before claiming a cost win.

## Question-blind controls (Dec. 27, 2026)

A retrieval system should outperform shortcuts that ignore the question. On the identical 621 eligible questions in 252 papers, compare three fixed, question-independent sets of at most eight paragraphs (the abstract is paragraph zero) with the prior BM25 cache. Each fixed set remains constant across a paper session. The random set uses a deterministic, paper-ID-derived seed, not question content or labels. All byte accounting is unchanged, including manifest and repeated request costs.

| Policy | Selected any/621 | Available any/621 | Available all/621 | Cached bytes | Cheaper and fully covered paper sessions/252 |
|---|---:|---:|---:|---:|---:|
| First eight |171|171|123|1,207,087|36|
| Last eight |110|110|86|1,129,568|16|
| Seeded random eight |118|118|86|1,130,639|19|
| BM25 eight |365|408|342|1,645,274|77|

The first-eight shortcut alone retains complete evidence for 27.5% of these questions. BM25's per-question selection covers 365/621 (58.8%) versus 171/621; accumulation across the prescribed paper session raises it to 408/621 (65.7%). BM25 uses more modeled compressed bytes than the shortcuts but remains below the full-state 2,042,054-byte comparator. These are observed **evidence availability** results on the same development cohort, not independent model performance, answer accuracy or measured cost. Random here is one deterministic control, not an estimate over repeated draws. No rule was tuned using the answer keys. The next experiment still requires actual independently scored answers and abstention.

Run `python3 measure-bm25.py` as above, then `python3 position-control.py qasper-train-dev-v0.3.tgz bm25-results.json`. The new script verifies both input SHA-256 digests, unique question IDs, and each reconstructed gold evidence set, and reproduces the previous BM25 counts and bytes before reporting the comparisons. The [aggregate output](./position-control-summary.json) matched across two runs on Python 3.12.16 (default and PYTHONHASHSEED=42). No corpus or per-question text is republished.
