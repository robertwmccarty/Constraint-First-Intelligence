"""Retrospective evidence coverage experiment; not a model accuracy benchmark."""
from pathlib import Path
import hashlib, json, gzip, re, math, collections
ROOT=Path(__file__).parent
REV="6e2ce37c0447039c3cd20b42f0c254d84d8e6678"
PATH="versioned-transfer-baseline.md"
EXPECTED="efff52ea27f440ae34a5e57aa4b00b5fe980da97fd46fb495baca5ce67fa5a29"
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(x):return gzip.compress(json.dumps(x,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode(),mtime=0)
raw=(ROOT/"source.md").read_bytes()
assert sha(raw)==EXPECTED
chunks=re.split(r"\n\s*\n",raw.decode().strip())
# Generic, question-independent index. No tuned weights or learned embeddings.
stop=set("a an the or and is are was were to of for with on in it this that can does do did be how what which when who why from as at by has have had each there than about our".split())
def words(s):return set(re.findall(r"[a-z0-9]+",s.lower()))-stop
sets=[words(s) for s in chunks];df=collections.Counter(t for ss in sets for t in ss)
def retrieve(q,k):
    terms=words(q)
    def score(i):
        return sum(math.log((len(chunks)+1)/(df[t]+1))+1 for t in terms&sets[i])/(math.sqrt(len(sets[i])) or 1)
    return sorted(range(len(chunks)),key=lambda i:(-score(i),i))[:k]
# Source-specific gold spans hand-labeled from the public document, not blind.
# Evidence presence ≠ generation accuracy. Later questions test details beyond a summary.
cases=[
 ("initial","What were the warm and cold byte totals under the original full versus unified diff example?",[3,4]),
 ("initial","What must a receiver independently verify before relying on a compact versioned update?",[9]),
 ("initial","How many source revisions and modified or added files did the follow-up reconstruct?",[13]),
 ("initial","How much did negotiated transfer save warm, cost cold, and how often did the warm revision actually save?",[14,15]),
 ("later","Which system command and access prerequisites are needed to reproduce the original baseline?",[7]),
 ("later","What does the modeled 9.6% break-even assume and what overhead is omitted?",[15,16]),
 ("later","Do the local decode timings demonstrate faster execution, and why not?",[10]),
 ("later","What approach permits full state on a miss or when it is cheaper and what request bytes were charged?",[14,16]),
 ("later","Does the study establish actual model accuracy or independent replication, and was it a wire-byte benchmark?",[4,16]),
]
manifest={"revision":REV,"path":PATH,"sha256":EXPECTED,"paragraphs":[{"id":i,"sha256":sha(s.encode())} for i,s in enumerate(chunks)]}
digest=sha(json.dumps(manifest,sort_keys=True,separators=(",",":")).encode())
def request(q):return {"manifest_sha256":digest,"question":q}
def response(ids):return {"manifest_sha256":digest,"evidence":[{"id":i,"text":chunks[i]} for i in ids]}
def verify(resp,expected_digest=digest):
    if resp["manifest_sha256"]!=expected_digest:return False
    e=resp["evidence"]
    return len({r["id"] for r in e})==len(e) and all(type(r["id"]) is int and 0<=r["id"]<len(chunks) and sha(r["text"].encode())==manifest["paragraphs"][r["id"]]["sha256"] for r in e)
full=len(pack({"revision":REV,"path":PATH,"sha256":EXPECTED,"source":raw.decode()}))
manifest_bytes=len(pack(manifest)); output={"source":{"revision":REV,"path":PATH,"sha256":EXPECTED,"paragraph_count":len(chunks),"utf8_bytes":len(raw),"full_source_gzip_envelope":full,"manifest_gzip":manifest_bytes},"cases":[],"policies":{}}
for k in [1,3,5,8]:
    rows=[]
    for group,q,gold in cases:
        ids=retrieve(q,k); packet=response(ids);assert verify(packet)
        req=len(pack(request(q))); resp=len(pack(packet)); complete=set(gold)<=set(ids)
        rows.append({"group":group,"question":q,"required_paragraphs":gold,"retrieved":ids,"complete":complete,"request_bytes":req,"response_bytes":resp})
    # Full source once is the fair re-use baseline for many future questions.
    # Also report independent fresh transfers as a distinct scenario.
    warm=sum(r["request_bytes"]+r["response_bytes"] for r in rows)
    output["policies"][str(k)]={"all_questions":len(rows),"evidence_complete":sum(r["complete"] for r in rows),"later_complete":sum(r["complete"] and r["group"]=="later" for r in rows),"warm_selective_total":warm,"cold_selective_total":manifest_bytes+warm,"cold_full_cached_once":full,"cold_full_sent_each_question":full*len(rows),"oracle_fallback_cold":manifest_bytes+warm+sum(full for r in rows if not r["complete"]),"rows":rows}
# Verify exact integrity, not authenticity or completeness.
good=response([3]); bad={"manifest_sha256":digest,"evidence":[{"id":3,"text":chunks[3]+" "}]}
stale=dict(good,manifest_sha256="0"*64)
empty=response([])
controls={"exact_chunk_passes":verify(good),"changed_chunk_rejected":not verify(bad),"stale_manifest_rejected":not verify(stale),"empty_packet_integrity_passes":verify(empty),"empty_packet_evidence_incomplete":not set(cases[0][2])<=set()}
assert all(controls.values())
output["controls"]=controls
output["limits"]="One actual public guide; retrospective hand-labeled questions, simple lexical retrieval, no model answers, no independent review, no network transport measurement. Manifest assumed trusted; omitted paragraph checks are case-specific oracle, not deployable selection. Full source cached once assumes receiver can retain entire document; later questions are retrospective, not held out."
(ROOT/"result.json").write_text(json.dumps(output,indent=2,ensure_ascii=False)+"\n")
print(json.dumps({"source":output["source"],"policies":{k:{p:v for p,v in vals.items() if p!="rows"} for k,vals in output["policies"].items()},"controls":controls},indent=2))
