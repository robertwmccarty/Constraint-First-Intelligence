"""Pinned real QASPER retrieval-only benchmark, not LLM accuracy or token/cost savings.
Compare frozen full-text retrieval vs constraint-filtered sender with shared receiver text.
Two explicit byte ledgers: query-only context; amortized representation + query context.
No query-dependent encoder, no fabricated answers, no API calls. QASPER CC BY 4.0.
"""
import hashlib,json,math,re,collections,statistics
from pathlib import Path
import pyarrow.parquet as pq
ROOT=Path(__file__).parent; FILE=ROOT/'qasper-validation-06806e4.parquet';assert hashlib.sha256(FILE.read_bytes()).hexdigest()=='089781b91c337d348dd9e8b57cc8adc100ed2d9cab84a6127402bcccf1559222'
N=lambda s:' '.join((s or '').split()); TOK=lambda s:re.findall(r'[a-z0-9_]+',s.lower())
DUMP=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
PAT=re.compile(r'\b(must|should|only|not|never|at least|at most|require|except|cannot|if|unless|\d+(?:\.\d+)?%?)\b',re.I)
def spans(s):
 ss=re.split(r'(?<=[.!?])\s+',s); return ' '.join([x for x in ss if PAT.search(x)] or ss[:1])
def index(rows):
 parts=[collections.Counter(TOK(r['text'])) for r in rows];n=len(parts);avg=sum(sum(x.values()) for x in parts)/max(n,1);df=collections.Counter(k for p in parts for k in p)
 return parts,n,avg,df
def rank(rows,ix,q):
 parts,n,avg,df=ix;qs=set(TOK(q)); scored=[]
 for j,(r,p) in enumerate(zip(rows,parts)):
  size=sum(p.values());score=0
  for w in qs:
   tf=p[w]
   if tf:score+=math.log(1+(n-df[w]+.5)/(df[w]+.5))*tf*2.2/(tf+1.2*(.25+.75*size/max(avg,1)))
  scored.append((score,j))
 return [rows[j] for _,j in sorted(scored,key=lambda x:(-x[0],x[1]))]
def serialize_context(rows):return DUMP(rows)
def retrieve(ranked,limit):
 if limit<2:return [],0
 out=[]
 for r in ranked:
  proposed=out+[r]
  if len(serialize_context(proposed))<=limit:out=proposed
 return out,len(serialize_context(out))
def evidence_groups(ann,alltexts):
 # Score a complete native evidence annotation only when all its paragraphs map exactly.
 groups=[]
 for a in ann['answer']:
  if a['unanswerable']:continue
  ev=set(N(s) for s in a['evidence'] if N(s))
  if ev and ev<=alltexts:groups.append(ev)
 return groups
records=[];papers=0;excluded=0;rep_hashes=[];caps=[8000,16000]
for paper in pq.read_table(FILE).to_pylist():
 qas=paper['qas'];K=min(5,len(qas['question']))
 if K<5:continue # common paper cohort, first five naturally occurring different questions
 rows=[]
 for i,ps in enumerate(paper['full_text']['paragraphs']):
  for j,t in enumerate(ps):
   if N(t):rows.append({'id':f'{i}:{j}','text':N(t)})
 if len(rows)<4:continue
 papers+=1
 # Build static indexes once per paper/overlap before the question loop.
 alltexts={r['text'] for r in rows};base_ix=index(rows)
 for overlap in [0,.2,.5,.8]:
  mid=len(rows)//2;pad=round(len(rows)*overlap/2);a=rows[:min(len(rows),mid+pad)];b=rows[max(0,mid-pad):];ids={r['id'] for r in b};sender=[r for r in a if r['id'] not in ids]
  # Exact source-identity dedup, no lossy Jaccard collapse; one immutable ID per paragraph.
  c_rows=rows; d_rows=[dict(r,text=spans(r['text'])) for r in sender]+b
  assert len({r['id'] for r in d_rows})==len(rows)
  d_ix=index(d_rows);c_bytes=len(DUMP(c_rows));d_bytes=len(DUMP(d_rows));rep_hashes.append({'paper':paper['id'],'overlap_requested':overlap,'actual_overlap':len(a)+len(b)-len(rows),'paragraphs':len(rows),'c_hash':hashlib.sha256(DUMP(c_rows)).hexdigest(),'d_hash':hashlib.sha256(DUMP(d_rows)).hexdigest(),'c_bytes':c_bytes,'d_bytes':d_bytes})
  for qi,(q,ann) in enumerate(zip(qas['question'][:5],qas['answers'][:5])):
   groups=evidence_groups(ann,alltexts)
   if not groups:
    if overlap==0:excluded+=1
    continue
   b_rank=rank(rows,base_ix,q);d_rank=rank(d_rows,d_ix,q)
   for cap in caps:
    # Query text is same for all; no answers are generated. Charge UTF-8 query + selected context.
    qbytes=len(q.encode('utf-8'))
    for k in [1,5]:
     for meth,ranking,setup in [('B',b_rank,0),('C',b_rank,c_bytes),('D',d_rank,d_bytes),('D_query_only',d_rank,0)]:
      # ceil to enforce an integral per-query cap (conservative amortization).
      charge=math.ceil(setup/k);limit=cap-qbytes-charge
      out,ctx=retrieve(ranking,limit)
      actual=qbytes+charge+ctx
      feasible=actual<=cap
      textset={r['text'] for r in out}
      complete=feasible and any(g<=textset for g in groups)
      partial=max((len(g&textset)/len(g) for g in groups),default=0) if feasible else 0
      records.append({'paper':paper['id'],'q':qas['question_id'][qi],'overlap':overlap,'k':k,'cap':cap,'method':meth,'setup_bytes':setup,'query_bytes':qbytes,'context_bytes':ctx,'amortized_total_bytes':actual,'feasible':feasible,'exact_evidence_complete':bool(complete),'best_evidence_fraction':round(partial,6)})
# No silently over-budget results may count as successful.
assert not any(r['exact_evidence_complete'] and not r['feasible'] for r in records)
summary=[]
for cap in caps:
 for ov in [0,.2,.5,.8]:
  for k in [1,5]:
   for meth in ['B','C','D','D_query_only']:
    rs=[r for r in records if r['cap']==cap and r['overlap']==ov and r['k']==k and r['method']==meth];n=len(rs)
    summary.append({'cap_bytes':cap,'overlap_target':ov,'k':k,'method':meth,'n':n,'feasible':sum(r['feasible'] for r in rs),'complete_gold_evidence':sum(r['exact_evidence_complete'] for r in rs),'mean_setup_bytes':round(statistics.mean(r['setup_bytes'] for r in rs),1) if rs else None})
report={'revision':'06806e4608976fc2fac0a090ac425d5b2b29caf4','dataset_sha256':hashlib.sha256(FILE.read_bytes()).hexdigest(),'papers_common_K5_cohort':papers,'excluded_no_complete_exact_text_evidence':excluded,'eligible_questions':papers*5-excluded,'scope':'Exact full-paragraph evidence coverage, not answer accuracy; excludes annotations lacking fully exact paragraph matches; no model inference/tokenizer. Byte ledger counts serialized source representation + UTF-8 question and selected context; B server-side retrieval index not counted as transferred, C/D charge representation upfront; not measured cost. D_query_only isolating quality loss/benefit at equal query context only. K20/50 impossible on this validation split. No conflict injections or missing-clue tests yet.','summary':summary}
(ROOT/'retrieval-gate-aggregate.json').write_text(json.dumps(report,indent=2)+'\n');(ROOT/'retrieval-gate-cases.jsonl').write_text('\n'.join(json.dumps(r) for r in records)+'\n');(ROOT/'retrieval-gate-representations.json').write_text(json.dumps(rep_hashes,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='summary'},indent=2))
for r in summary:
 if r['cap_bytes']==16000 and r['overlap_target'] in [0,.8]:print(r)
