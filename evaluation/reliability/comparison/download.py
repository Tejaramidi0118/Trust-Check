from pathlib import Path
import requests,hashlib,json
D=Path(__file__).resolve().parent
cache=D.parents[1]/'readiness/model-cache'
for repo,rev,name in [('Thermostatic/community-forensics-frontier-detector-2026-08','16db135220b318d811b207db576d90368980b595','model.safetensors'),('Junwei-Xi/Dual-Data-Alignment','4390d9023899196b437480bb6a441915ef5d816c','DDA_ckpt.pth')]:
 meta=requests.get(f'https://huggingface.co/api/models/{repo}/revision/{rev}?blobs=true',timeout=20).json()
 f=next(x for x in meta['siblings'] if x['rfilename']==name)
 dest=cache/('trial-'+name)
 if not dest.exists():
    with requests.get(f'https://huggingface.co/{repo}/resolve/{rev}/{name}',timeout=90,stream=True) as resp:
        if resp.status_code!=200:raise RuntimeError(resp.status_code)
        with dest.with_suffix('.partial').open('wb') as out:
            for part in resp.iter_content(1024*1024):out.write(part)
    assert hashlib.file_digest(dest.with_suffix('.partial').open('rb'),'sha256').hexdigest()==f['lfs']['sha256']
    dest.with_suffix('.partial').rename(dest)
 assert hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()==f['lfs']['sha256']
 (D/(name+'.json')).write_text(json.dumps(dict(repo=repo,revision=rev,file=f),indent=2))
 print(name,'verified',flush=True)
