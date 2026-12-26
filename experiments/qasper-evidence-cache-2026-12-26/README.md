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
