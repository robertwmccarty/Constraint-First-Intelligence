"""Bounded public-source transfer benchmark. Does not execute repository files."""
import urllib.request,json,gzip,hashlib,tempfile,pathlib,subprocess
REPO='robertwmccarty/Constraint-First-Intelligence'
# Six consecutive changes ending at the prior experiment, including additions and docs.
COMMITS=['5145b2b613410dc6159985e8d9ab0f0f8e98f55b','1b5d8167c15abe4a96558b7e09c1807c8639fd35','af05f6c3530129ce45fa9de72a454744a29eb264','53395b2ed852b3c7670852822708444538037a5e','f184d0373f6be9bcddcb399e71b8c5b80920982a','783115190ee4ff84bc7da1c1d47fc761832401a3']
def get(u):
    with urllib.request.urlopen(u,timeout=25) as r:return r.read()
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(x):return json.dumps(x,separators=(',',':'),sort_keys=True,ensure_ascii=False).encode()
def z(x):return gzip.compress(pack(x),mtime=0)
def fetch(rev,name):return get(f'https://raw.githubusercontent.com/{REPO}/{rev}/{name}').decode('utf-8')
rows=[]
for rev in COMMITS:
    j=json.loads(get(f'https://api.github.com/repos/{REPO}/commits/{rev}'))
    assert j['sha']==rev and len(j['parents'])==1
    oldrev=j['parents'][0]['sha']
    full=[];delta=[];base=[]
    for file in j['files']:
        name=file['filename'];status=file['status']
        # Only supported scoped paths; no rename/delete/binary/unsafe filenames.
        assert status in ('modified','added') and not pathlib.PurePosixPath(name).is_absolute() and '..' not in pathlib.PurePosixPath(name).parts and '\n' not in name
        new=fetch(rev,name); h=sha(new.encode())
        full.append({'path':name,'sha256':h,'content':new})
        if status=='added':
            delta.append({'path':name,'new_sha256':h,'content':new})
        else:
            old=fetch(oldrev,name);oh=sha(old.encode());base.append({'path':name,'sha256':oh,'content':old})
            patch=file.get('patch')
            assert patch
            delta.append({'path':name,'old_sha256':oh,'new_sha256':h,'patch':'--- a/'+name+'\n+++ b/'+name+'\n'+patch+'\n'})
    previous={'revision':oldrev,'files':base}
    curr={'revision':rev,'files':full}
    transfer={'base':oldrev,'revision':rev,'files':delta}
    def replay(data, cached):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            for row in cached:
                p=root/row['path'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(row['content'].encode())
            for row in data:
                p=root/row['path'];p.parent.mkdir(parents=True,exist_ok=True)
                if 'patch' in row:
                    if not p.exists() or sha(p.read_bytes())!=row['old_sha256']:return False
                    subprocess.run(['patch','--batch','--fuzz=0','-p1'],input=row['patch'].encode(),cwd=d,check=True,capture_output=True)
                else:p.write_bytes(row['content'].encode())
                if sha(p.read_bytes())!=row['new_sha256']:return False
            return all((root/r['path']).read_bytes()==r['content'].encode() for r in full)
    v=json.loads(gzip.decompress(z(transfer)))
    assert replay(v['files'],base)
    reconstructed=json.loads(gzip.decompress(z(curr)))
    assert reconstructed==curr and all(sha(x['content'].encode())==x['sha256'] for x in reconstructed['files'])
    stale=[]
    for x in base:stale.append({**x,'content':x['content']+'\n'})
    if base:assert not replay(v['files'],stale)
    # A bounded negotiation envelope; hash of exact cached manifest is 64 hexadecimal characters.
    # This is application framing overhead only; it is conservative to charge it on every query.
    req=len(pack({'have':sha(pack(previous))}))
    no_req=len(pack({'have':None}))
    f=len(z(curr));d=len(z(transfer));b=len(z(previous)) if base else 0
    rows.append({'rev':rev,'base':oldrev,'modified':len(base),'added':len(full)-len(base),'full_gzip':f,'delta_gzip':d,'base_gzip':b,'warm_negotiation_request_bytes':req,'cold_negotiation_request_bytes':no_req,'warm_net':min(f,d)+req,'cold_net':f+no_req,'stale_rejected':bool(base),'exact_files':len(full)})
    print(json.dumps(rows[-1]),flush=True)
print(json.dumps({'rows':rows,'summary':{k:sum(r[k] for r in rows) for k in ['full_gzip','delta_gzip','base_gzip','warm_net','cold_net','exact_files']}},indent=2))
