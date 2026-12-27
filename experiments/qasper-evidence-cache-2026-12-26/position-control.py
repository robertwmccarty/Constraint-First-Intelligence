"""Question-blind position control on the same QASPER development cohort.
No model calls. Human-annotated evidence availability, not answer accuracy.
"""
import collections, gzip, hashlib, json, random, tarfile, sys
from pathlib import Path

def sha(b): return hashlib.sha256(b).hexdigest()
def ser(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def size(x): return len(gzip.compress(ser(x),mtime=0))
archive=Path(sys.argv[1]); previous=Path(sys.argv[2])
assert sha(archive.read_bytes())=="a28fdf966db827bcee3d873107d6b6669864fb7ca8fbf73a192f5e39191bdb5a"
with tarfile.open(archive) as t:
    raw=t.extractfile('qasper-dev-v0.3.json').read()
assert sha(raw)=="2ae7ee62a65b1c4225791c70de80c2aad4e8998cf1fd4f09a53103db4f21af93"
papers=json.loads(raw)
assert sha(previous.read_bytes())=="f07c58ad64c726b1d503d814baf79cd1b42d5459f85e19c0d45f67c4dfdc21e6"
bm=json.loads(previous.read_text())
rows=collections.defaultdict(list)
for row in bm['rows']: rows[row['paper']].append(row)
assert len(rows)==252 and sum(map(len,rows.values()))==621
assert len({(r['paper'],r['question_id']) for r in bm['rows']})==621
results={}
for policy in ('first8','last8','random8','bm25'):
    counters=collections.Counter()
    for paper, rr in sorted(rows.items()):
        p=papers[paper]
        chunks=[p['abstract']]+[c for s in p['full_text'] for c in s['paragraphs']]
        manifest={'paper':paper,'hashes':[sha(c.encode()) for c in chunks]}
        digest=sha(ser(manifest)); cache=set(); b=size(manifest)
        whole=size({'paper':paper,'chunks':chunks})
        qmap={q['question_id']:q for q in p['qas']}
        coverage=0
        for row in rr:
            q=qmap[row['question_id']]
            gold=[{chunks.index(e) for e in a['answer']['evidence']} for a in q['answers']]
            assert [sorted(g) for g in gold]==row['gold_sets']
            if policy=='first8': ids=list(range(min(8,len(chunks))))
            elif policy=='last8': ids=list(range(max(0,len(chunks)-8),len(chunks)))
            elif policy=='random8': ids=random.Random(sha(paper.encode())).sample(range(len(chunks)),min(8,len(chunks)))
            else: ids=row['policies']['8']['selected']
            selected=set(ids); new=selected-cache
            req={'manifest_sha256':digest,'question':q['question'],'k':8,'known':sorted(cache)}
            resp={'manifest_sha256':digest,'selected':ids,'evidence':[{'id':i,'text':chunks[i]} for i in ids if i in new]}
            b+=size(req)+size(resp); cache.update(new)
            a=int(any(g<=cache for g in gold)); coverage+=a
            counters.update({'questions':1,'selected_any':int(any(g<=selected for g in gold)),'available_any':a,
                'selected_all':int(all(g<=selected for g in gold)),'available_all':int(all(g<=cache for g in gold))})
        counters.update({'papers':1,'cached_bytes':b,'whole_cached_once_bytes':whole,
            'cheaper_and_all_questions_any_evidence':int(b<whole and coverage==len(rr))})
    results[policy]=dict(counters)
for f in ('selected_any','available_any','selected_all','available_all','cached_bytes','whole_cached_once_bytes'):
    assert results['bm25'][f]==bm['policies']['8'][f], (f,results['bm25'][f], bm['policies']['8'][f])
print(json.dumps(results,indent=2))
