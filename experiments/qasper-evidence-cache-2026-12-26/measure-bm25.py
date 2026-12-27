"""Independent human evidence retrieval benchmark, not answer accuracy.
QASPER v0.3 development split, BM25 k1=1.2 b=0.75, no fitted parameters.
"""
import collections,gzip,hashlib,json,math,re,tarfile
from pathlib import Path
P=Path(__file__).parent
EXPECTED='a28fdf966db827bcee3d873107d6b6669864fb7ca8fbf73a192f5e39191bdb5a'
def sha(b):return hashlib.sha256(b).hexdigest()
def ser(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def pack(x):return len(gzip.compress(ser(x),mtime=0))
f=P/'qasper-train-dev-v0.3.tgz'
assert sha(f.read_bytes())==EXPECTED
with tarfile.open(f) as t:
    assert t.getmember('qasper-dev-v0.3.json').isfile()
    raw=t.extractfile('qasper-dev-v0.3.json').read()
docs=json.loads(raw)
stop=set('a an the or and is are was were to of for with on in it this that can does do did be how what which when who why from as at by has have had each there than about our'.split())
def tokens(s):return [t for t in re.findall(r'[a-z0-9]+',s.lower()) if t not in stop]
def words(s):return set(tokens(s))
ks=(1,3,5,8)
global_stats={k:collections.Counter() for k in ks}; excludes=collections.Counter(); rows=[]; sessions=[]
for paper,p in sorted(docs.items()):
    chunks=[p['abstract']]+[c for s in p['full_text'] for c in s['paragraphs']]
    idx=collections.defaultdict(list)
    for i,c in enumerate(chunks):idx[c].append(i)
    # Freeze selection by pre-existing question id; no lexical score or outcome used to select or order.
    cases=[]
    for q in sorted(p['qas'],key=lambda q:q['question_id']):
        answers=[a['answer'] for a in q['answers']]
        if not answers:excludes['no_annotations']+=1;continue
        if all(a['unanswerable'] for a in answers):excludes['all_unanswerable']+=1;continue
        if any(a['unanswerable'] for a in answers):excludes['disagreement_answerability']+=1;continue
        if any(not a['evidence'] for a in answers):excludes['missing_evidence']+=1;continue
        if any(e.startswith('FLOAT SELECTED') for a in answers for e in a['evidence']):excludes['figure_or_table']+=1;continue
        if any(len(idx[e])!=1 for a in answers for e in a['evidence']):excludes['nonunique_or_unmapped_text']+=1;continue
        gold=[{idx[e][0] for e in a['evidence']} for a in answers]
        cases.append((q['question_id'],q['question'],gold))
    if not cases:continue
    manifest={'paper':paper,'hashes':[sha(c.encode()) for c in chunks]}
    digest=sha(ser(manifest)); mb=pack(manifest)
    full=pack({'paper':paper,'chunks':chunks})
    ss=[collections.Counter(tokens(c)) for c in chunks]; df=collections.Counter(t for s in ss for t in s); lengths=[sum(s.values()) for s in ss]; avgdl=sum(lengths)/len(lengths) or 1
    caches={k:set() for k in ks}; totals={k:collections.Counter() for k in ks}
    sess={'paper':paper,'questions':len(cases),'chunks':len(chunks),'full_bytes':full,'manifest_bytes':mb,'policies':{}}
    for qid,q,gold in cases:
        terms=words(q)
        def score(i):
            norm=1.2*(1-0.75+0.75*lengths[i]/avgdl)
            return sum(math.log(1+(len(chunks)-df[t]+0.5)/(df[t]+0.5))*ss[i][t]*2.2/(ss[i][t]+norm) for t in sorted(terms & ss[i].keys()))
        ranked=sorted(range(len(chunks)),key=lambda i:(-score(i),i))
        row={'paper':paper,'question_id':qid,'annotations':len(gold),'gold_sets':[sorted(g) for g in gold],'policies':{}}
        for k in ks:
            ids=ranked[:k]; selected=set(ids); cache=caches[k]; new=selected-cache
            def cost(known,new):
                req={'manifest_sha256':digest,'question':q,'k':k,'known':sorted(known)}
                resp={'manifest_sha256':digest,'selected':ids,'evidence':[{'id':i,'text':chunks[i]} for i in ids if i in new]}
                return pack(req)+pack(resp)
            cached=cost(cache,new); uncached=cost(set(),selected)
            assert all(manifest['hashes'][i]==sha(chunks[i].encode()) for i in new)
            cache.update(new)
            # Selected vs accumulated; any one complete annotated evidence set, plus stricter all annotations.
            rec={'selected_any':int(any(g<=selected for g in gold)),'available_any':int(any(g<=cache for g in gold)),
                 'selected_all':int(all(g<=selected for g in gold)),'available_all':int(all(g<=cache for g in gold)),
                 'cached_bytes':cached,'uncached_bytes':uncached}
            row['policies'][str(k)]=rec|{'selected':ids}
            totals[k].update(rec); totals[k]['questions']+=1
        rows.append(row)
    for k in ks:
        t=totals[k]; t['cached_bytes']+=mb;t['uncached_bytes']+=mb;t['whole_cached_once_bytes']=full
        t['papers']=1;t['cache_cheaper_papers']=int(t['cached_bytes']<full);t['cache_cheaper_and_all_questions_any_evidence']=int(t['cached_bytes']<full and t['available_any']==len(cases))
        sess['policies'][str(k)]=dict(t);global_stats[k].update(t)
    sessions.append(sess)
eligible=len(rows);allq=sum(len(p['qas']) for p in docs.values())
assert eligible+sum(excludes.values())==allq
assert all(v['questions']==eligible and v['papers']==len(sessions) for v in global_stats.values())
assert all(v['selected_any']<=v['available_any']<=eligible and v['selected_all']<=v['available_all']<=v['available_any'] for v in global_stats.values())
result={'ranker':'BM25 k1=1.2 b=0.75','source_url':'https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-train-dev-v0.3.tgz','archive_sha256':EXPECTED,'dev_sha256':sha(raw),'papers_total':len(docs),'questions_total':allq,'eligible_questions':eligible,'excluded':dict(excludes),'eligible_papers':len(sessions),'policies':{str(k):dict(v) for k,v in global_stats.items()},'sessions':sessions,'rows':rows}
(P/'bm25-results.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('sessions','rows')},indent=2))
