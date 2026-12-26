# When does a version-aware evidence cache beat a full local copy?
This follow-up uses six actual immutable public Markdown documents (36,911 UTF-8 source bytes, 133 blank-line chunks). The source blob IDs and rules were fixed before creating a new self-authored eighteen-question set. Six initial, ten later answerable questions plus two deliberately unanswerable controls. The previously studied transfer guide remains a distractor only. The questions are not independently authored and evidence labels are not a model answer benchmark.

Run `python3 measure.py` (standard library only), from this directory. The script verifies the six exact Git blob hashes, frozen source and question file digests, reruns a fixed lexical ranking, checks nine packet/cache integrity controls, and writes results.json. It reports byte lengths of gzip-compressed JSON envelopes, not actual network packets or tokens.

## Results
| Top k | Selected evidence complete / 16 | Available at question time / 16 | Remote uncached bytes | Remote cached bytes |
|---:|---:|---:|---:|---:|
|1|2|2|15,824|16,122|
|3|5|6|21,074|20,741|
|5|7|7|25,962|24,181|
|8|11|11|36,308|27,668|

Full corpus once: **15,141 bytes**, then ordinary local lookup without remote queries. The cold manifest including all hashes costs 5,953 bytes. The first query alone uses 6,507–7,345 bytes for the tested policies, but completeness varies; that is not evidence of equal correctness. Cache at k=8 saves 23.8% relative to the same uncached remote protocol, yet still costs 82.7% more than caching the corpus locally and only retrieves all annotated evidence for 11/16 answerable questions. At k=1, cache inventory overhead exceeds savings. The local lexical baseline has exactly the same selected top-k evidence as the remote ranker, and a full local source can support a fallback without a remote query. We did not use an oracle fallback or assume that a model sees the entire cached source.

**Label limitation found after freeze:** the fifth question says “two possible reviewer states” where the counterexample requires three. Its wording is defective; the frozen raw counts stay intact, and the reader should not equate any coverage score on that question with a correct answer. Removing this question from the answerable coverage denominator is a sensitivity check, not a replacement run; full transport costs remain unchanged. Excluding it, selected/available coverage is 2/15 and 2/15 (k=1), 4/15 and 5/15 (k=3), 6/15 and 6/15 (k=5), and 10/15 and 10/15 (k=8). Two unanswerable queries are excluded from evidence-completeness counts. No model abstention or accuracy measured.

## Why this matters
A pointer or a digest is not all the evidence required to answer a question. Even when a cache reduces retransmission, its manifest, queries, inventory, proof and retrieval misses must all be counted. A strong control is cached full state with **local** retrieval, not repeated insertion of the whole source into every model prompt. Score coverage at the time of the question, never with future cache contents. For the next test, recruit a genuinely independent question author and grader, freeze the answerability rubric, include much larger source sets and revision changes, and measure actual model answers and token/billing/verification overhead separately. No general optimality, production energy savings, or adoption claim.
