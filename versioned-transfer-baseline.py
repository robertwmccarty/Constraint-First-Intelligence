"""Read-only bounded measurement of actual public source revisions. No application code executed."""
import urllib.request, json, gzip, hashlib, time, pathlib, subprocess, tempfile
OLD="f184d0373f6be9bcddcb399e71b8c5b80920982a"
NEW="783115190ee4ff84bc7da1c1d47fc761832401a3"
REPO="robertwmccarty/Constraint-First-Intelligence"
def get(u):
    t=time.perf_counter()
    with urllib.request.urlopen(u,timeout=25) as r:
        d=r.read()
    return d,round((time.perf_counter()-t)*1000,2)
def sha(b): return hashlib.sha256(b).hexdigest()
def pack(x): return json.dumps(x,separators=(",",":"),sort_keys=True,ensure_ascii=False).encode()
def z(x): return gzip.compress(x,mtime=0)
raw,api_ms=get(f"https://api.github.com/repos/{REPO}/commits/{NEW}")
commit=json.loads(raw);assert commit["parents"][0]["sha"]==OLD
old={};new={};delta=[];fetch={}
for file in commit["files"]:
    name=file["filename"];assert file["status"]=="modified" and file.get("patch")
    old[name],a=get(f"https://raw.githubusercontent.com/{REPO}/{OLD}/{name}")
    new[name],b=get(f"https://raw.githubusercontent.com/{REPO}/{NEW}/{name}")
    fetch[name]={"old_ms":a,"new_ms":b}
    delta.append({"path":name,"old_sha256":sha(old[name]),"new_sha256":sha(new[name]),"patch":"--- a/"+name+"\n+++ b/"+name+"\n"+file["patch"]+"\n"})
full=pack({"revision":NEW,"files":[{"path":n,"sha256":sha(b),"content":b.decode()} for n,b in new.items()]})
base=pack({"revision":OLD,"files":[{"path":n,"sha256":sha(b),"content":b.decode()} for n,b in old.items()]})
patch=pack({"base":OLD,"revision":NEW,"files":delta})
t=time.perf_counter()
with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d)
    for x in json.loads(gzip.decompress(z(base)))["files"]:
        f=root/x["path"];f.parent.mkdir(parents=True,exist_ok=True);f.write_text(x["content"])
    for x in json.loads(gzip.decompress(z(patch)))["files"]:
        f=root/x["path"];assert sha(f.read_bytes())==x["old_sha256"]
        subprocess.run(["patch","--batch","--fuzz=0","-p1"],input=x["patch"].encode(),cwd=d,check=True,capture_output=True)
        assert sha(f.read_bytes())==x["new_sha256"] and f.read_bytes()==new[x["path"]]
    assert len(list(root.rglob("*.py")))==len(new)
delta_ms=round((time.perf_counter()-t)*1000,2)
t=time.perf_counter()
for x in json.loads(gzip.decompress(z(full)))["files"]:
    assert sha(x["content"].encode())==x["sha256"] and x["content"].encode()==new[x["path"]]
full_ms=round((time.perf_counter()-t)*1000,2)
result={"repo":REPO,"prior":OLD,"current":NEW,"file_hashes":{n:{"prior":sha(old[n]),"current":sha(new[n])} for n in new},"bytes":{"full_json":len(full),"delta_json":len(patch),"prior_json":len(base),"full_gzip":len(z(full)),"delta_gzip":len(z(patch)),"cold_prior_plus_delta_gzip":len(z(base))+len(z(patch))},"fetch_ms":fetch,"api_ms":api_ms,"local_delta_materialize_ms":delta_ms,"local_full_decode_verify_ms":full_ms,"exact_current_bytes_verified":len(new),"limitation":"Illustrative single actual code change; gzip of application payloads, not HTTP wire bytes, token count, latency benchmark, or evidence of independent use. Prior acquisition not free for cold receiver."}
print(json.dumps(result,indent=2))
