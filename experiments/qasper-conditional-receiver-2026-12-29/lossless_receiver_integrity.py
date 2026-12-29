"""Pinned real-QASPER lossless receiver-side dictionary control (ordinary DEFLATE).
Both methods exact-deduplicate against the same receiver ID/text cache; only sender-only
records transmitted. D seeds zlib with a receiver-derived dictionary (not a novel code).
Each actual packet includes a format byte, full cache digest and payload digest; conditional packets also include dictionary digest.
No LLM or simulated accuracy. Cold cache/fallback cost kept separate.
"""
from pathlib import Path
import hashlib,json,zlib,statistics,collections
import pyarrow.parquet as pq
R=Path(__file__).parent;f=R/'qasper-validation-06806e4.parquet'; assert hashlib.sha256(f.read_bytes()).hexdigest()=='089781b91c337d348dd9e8b57cc8adc100ed2d9cab84a6127402bcccf1559222'
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
def comp(x,d):
 c=zlib.compressobj(level=9,zdict=d);return c.compress(x)+c.flush()
def decomp(x,d):
 c=zlib.decompressobj(zdict=d);return c.decompress(x)+c.flush()
results=[];stale_rejected=0;missing_rejected=0
H=lambda x:hashlib.sha256(x).digest()
def packet(payload,receiver,conditional):
 raw=dump(receiver);dictionary=raw[-32768:]; encoded=comp(payload,dictionary) if conditional else zlib.compress(payload,9)
 return bytes([int(conditional)])+H(raw)+H(payload)+(H(dictionary) if conditional else b"")+encoded
def recover(frame,receiver):
 if receiver is None or H(dump(receiver))!=frame[1:33]:raise ValueError("receiver cache mismatch")
 d=dump(receiver)[-32768:]; flag=frame[0]; expected=frame[33:65]; offset=65
 if flag==1:
  if H(d)!=frame[65:97]:raise ValueError("dictionary mismatch")
  offset=97; payload=decomp(frame[offset:],d)
 elif flag==0:payload=zlib.decompress(frame[offset:])
 else:raise ValueError("unknown format")
 if H(payload)!=expected:raise ValueError("payload mismatch")
 records=json.loads(payload); merged={r["id"]:r for r in receiver}
 for r in records:
  if r["id"] in merged:raise ValueError("duplicate ID")
  merged[r["id"]]=r
 return sorted(merged.values(),key=lambda r:tuple(map(int,r["id"].split(":"))))
for p in pq.read_table(f).to_pylist():
 rows=[{'id':f'{i}:{j}','text':' '.join(t.split())} for i,ps in enumerate(p['full_text']['paragraphs']) for j,t in enumerate(ps) if t and t.strip()]
 if len(rows)<4:continue
 for overlap in (0,.2,.5,.8):
  mid=len(rows)//2;pad=round(len(rows)*overlap/2);a=rows[:min(len(rows),mid+pad)];b=rows[max(0,mid-pad):];ids={r['id'] for r in b};payload=dump([r for r in a if r['id'] not in ids]);dictionary=dump(b)[-32768:]
  baseline=packet(payload,b,False);candidate=packet(payload,b,True);assert recover(baseline,b)==recover(candidate,b)==rows
  stale=[dict(r) for r in b];stale[0]["text"]+=" STALE"
  try:recover(candidate,stale)
  except ValueError:stale_rejected+=1
  else:raise AssertionError("stale cache accepted")
  try:recover(candidate,None)
  except ValueError:missing_rejected+=1
  else:raise AssertionError("missing receiver accepted")
  c=len(baseline);d=len(candidate);full=len(zlib.compress(dump(rows),9))+33
  results.append({'paper_id':p['id'],'overlap':overlap,'n':len(rows),'receiver_bytes':len(dump(b)),'sender_only_bytes':len(payload),'raw_union_zlib_bytes':full,'dedup_zlib_bytes':c,'dedup_joint_zdict_bytes':d,'net_saved_bytes':c-d,'exact_roundtrip':True,'cold_after_failed_delta_bytes':d+full})
summary=[]
for o in (0,.2,.5,.8):
 rs=[r for r in results if r['overlap']==o];c=sum(r['dedup_zlib_bytes'] for r in rs);d=sum(r['dedup_joint_zdict_bytes'] for r in rs);summary.append({'overlap_target':o,'papers':len(rs),'baseline_bytes':c,'conditional_bytes':d,'net_reduction_pct':round(100*(c-d)/c,3),'wins':sum(r['net_saved_bytes']>0 for r in rs),'ties':sum(r['net_saved_bytes']==0 for r in rs),'losses':sum(r['net_saved_bytes']<0 for r in rs),'mean_receiver_bytes':round(statistics.mean(r['receiver_bytes'] for r in rs)),'mean_cold_attempt_bytes':round(statistics.mean(r['cold_after_failed_delta_bytes'] for r in rs)),'mean_direct_full_bytes':round(statistics.mean(r['raw_union_zlib_bytes'] for r in rs))})
report={'stale_cache_rejected':stale_rejected,'missing_cache_rejected':missing_rejected,'scope':'Measured UTF-8 transport bytes for pinned native source paragraphs; complete ordered source-union reconstruction verified; packet carries actual receiver cache, payload and conditional dictionary SHA-256 digests, one format byte. Ordinary DEFLATE dictionary vs ordinary DEFLATE exact-dedup baseline. Receiver cache already present and verified; no claim of LLM intelligence or novelty. Zero positional overlap is not zero semantic mutual information. SHA-256 framing accounted; transport/protocol overhead beyond digest excluded; no latency/API cost. Cold fallback counted separately.','summary':summary}; print(json.dumps(report,indent=2));(R/'lossless-receiver-integrity.json').write_text(json.dumps(report,indent=2)+'\n');(R/'lossless-receiver-integrity-cases.jsonl').write_text('\n'.join(json.dumps(r) for r in results)+'\n')
