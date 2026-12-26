"""Frozen, self-authored evidence-coverage test, not model accuracy."""
from pathlib import Path
import json,gzip,hashlib,re,collections,math
P=Path(__file__).parent
def sha(b): return hashlib.sha256(b).hexdigest()
def ser(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def pack(x):return len(gzip.compress(ser(x),mtime=0))
assert sha((P/'sources.json').read_bytes())=='9a31c1a3e235cdb8d66e8e72fae252c664bbacca0d14b01a07c7465633d448ff'
assert sha((P/'frozen-cases.json').read_bytes())=='635d86110ac25a5e8cc7630d313ef796fa806c8c0b7a30814bb569488b5047c2'
docs=json.loads((P/'sources.json').read_text()); cases=json.loads((P/'frozen-cases.json').read_text())
chunks=[]; sources=[]
for d in docs:
 b=d['text'].encode()
 assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==d['sha']
 p=re.split(r'\n\s*\n',d['text'].strip())
 sources.append({k:v for k,v in d.items() if k!='text'}|{'sha256':sha(b),'start':len(chunks),'count':len(p)})
 chunks.extend(p)
assert len(chunks)==133
manifest={'sources':sources,'hashes':[sha(p.encode()) for p in chunks]}
digest=sha(ser(manifest))
full=pack({'manifest':{'sources':sources},'documents':[d['text'] for d in docs]})
manifest_bytes=pack(manifest)
stop=set('a an the or and is are was were to of for with on in it this that can does do did be how what which when who why from as at by has have had each there than about our'.split())
def words(s):return set(re.findall(r'[a-z0-9]+',s.lower()))-stop
ss=[words(c) for c in chunks];df=collections.Counter(t for s in ss for t in s)
def retrieve(q,k):
 terms=words(q)
 def score(i):return sum(math.log((len(chunks)+1)/(df[t]+1))+1 for t in sorted(terms&ss[i]))/(math.sqrt(len(ss[i])) or 1)
 return sorted(range(len(chunks)),key=lambda i:(-score(i),i))[:k]
def request(q,k,cache):return {'manifest_sha256':digest,'question':q,'k':k,'known':sorted(cache)}
def response(ids,cache):return {'manifest_sha256':digest,'selected':ids,'evidence':[{'id':i,'text':chunks[i]} for i in ids if i not in cache]}
def verify(resp,cache,k):
 # Verify against immutable trusted manifest. No assertion of sender authenticity, relevance, or gold completeness.
 try:
  if resp['manifest_sha256']!=digest:return None
  ids=resp['selected']; evidence=resp['evidence']
  if len(ids)!=k or any(type(i) is not int or not 0<=i<len(chunks) for i in ids) or len(set(ids))!=k:return None
  if any(type(i) is not int or not 0<=i<len(chunks) or sha(s.encode())!=manifest['hashes'][i] for i,s in cache.items()):return None
  new={}
  for r in evidence:
   i,s=r['id'],r['text']
   if type(i) is not int or not 0<=i<len(chunks) or i in new or sha(s.encode())!=manifest['hashes'][i]:return None
   new[i]=s
  if set(new)!=set(ids)-set(cache):return None
  return cache|new
 except (TypeError,KeyError,AttributeError):return None
out={'sources':sources,'manifest_bytes':manifest_bytes,'whole_corpus_cached_once_bytes':full,'source_bytes':sum(len(d['text'].encode()) for d in docs),'cases_sha256':sha((P/'frozen-cases.json').read_bytes()),'policies':{}}
for k in (1,3,5,8):
 cache={}; rows=[]
 for group,q,gold in cases:
  ids=retrieve(q,k); req=request(q,k,cache); resp=response(ids,cache)
  old=cache;cache=verify(resp,old,k);assert cache is not None
  plain_request=request(q,k,{});plain_response=response(ids,{})
  rows.append({'group':group,'question':q,'gold':gold,'selected':ids,'new_chunks':len(cache)-len(old),'selected_coverage':set(gold)<=set(ids) if gold else None,'available_coverage':set(gold)<=set(cache) if gold else None,'cache_request_bytes':pack(req),'cache_response_bytes':pack(resp),'uncached_request_bytes':pack(plain_request),'uncached_response_bytes':pack(plain_response),'selected_evidence_utf8_bytes':sum(len(chunks[i].encode()) for i in ids),'accumulated_evidence_utf8_bytes':sum(len(v.encode()) for v in cache.values())})
 def total(keys, subset=rows):return sum(sum(r[x] for x in keys) for r in subset)
 cp=['cache_request_bytes','cache_response_bytes'];up=['uncached_request_bytes','uncached_response_bytes']
 out['policies'][str(k)]={'cached_cold_total':manifest_bytes+total(cp),'uncached_cold_total':manifest_bytes+total(up),'cached_first_query':manifest_bytes+total(cp,rows[:1]),'uncached_first_query':manifest_bytes+total(up,rows[:1]),'selected_coverage':sum(r['selected_coverage'] is True for r in rows),'available_coverage':sum(r['available_coverage'] is True for r in rows),'later_selected_coverage':sum(r['selected_coverage'] is True and r['group']=='later' for r in rows),'later_available_coverage':sum(r['available_coverage'] is True and r['group']=='later' for r in rows),'answerable_count':sum(bool(r['gold']) for r in rows),'unanswerable_controls':sum(not r['gold'] for r in rows),'selected_evidence_utf8_bytes':total(['selected_evidence_utf8_bytes']),'accumulated_evidence_utf8_bytes':total(['accumulated_evidence_utf8_bytes']),'unique_cache_chunks':len(cache),'rows':rows}
good=response([3,4],{}); valid=verify(good,{},2)
bad=json.loads(json.dumps(good));bad['evidence'][0]['text']+=' '
stale=good|{'manifest_sha256':'0'*64}
dup=good|{'selected':[3,3]}
unknown=good|{'selected':[3,999]}
missing=good|{'evidence':good['evidence'][:1]}
repeated=good|{'evidence':good['evidence']+[good['evidence'][0]]}
out['controls']={'valid':valid is not None,'changed':verify(bad,{},2) is None,'stale':verify(stale,{},2) is None,'duplicate_selected':verify(dup,{},2) is None,'unknown':verify(unknown,{},2) is None,'missing':verify(missing,{},2) is None,'duplicate_evidence':verify(repeated,{},2) is None,'valid_cache_reuse':verify(response([3,4],valid),valid,2)==valid,'altered_cache':verify(response([3,4],valid),{3:'bad',4:chunks[4]},2) is None}
assert all(out['controls'].values())
out['limits']='One self-authored set frozen before ranking; not independent or blind. Evidence IDs are hand labels, not validated actual answers. Unanswerable controls are not scored as successful by vacuous coverage; no abstention model. No actual wire traffic, token counts, costs, timing, authenticity, or prospective independent adoption. Full cached source and local lexical top-k have identical selected evidence coverage; local full source has all evidence available without remote queries. No fallback policy used.'
(P/'results.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ('sources','policies')},indent=2))
for k,v in out['policies'].items():print(k,{a:b for a,b in v.items() if a!='rows'})
