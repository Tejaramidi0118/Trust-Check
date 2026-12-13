"""Fetch reviewed, pinned official source and hash-verified OpenAI CLIP weights."""
import hashlib,json
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent;CACHE=BASE.parent/'readiness/model-cache/universal';CACHE.mkdir(parents=True,exist_ok=True)
REV='030495aea3300a8b54c0ec37ec7fe1dd7e63c619';ROOT=f'https://raw.githubusercontent.com/WisconsinAIVision/UniversalFakeDetect/{REV}/'
files={'models/clip/model.py':BASE/'vendor/clip_model.py','LICENSE':BASE/'vendor/LICENSE','validate.py':BASE/'vendor/validate_reference.txt','pretrained_weights/fc_weights.pth':CACHE/'fc_weights.pth'}
meta={'repository':'https://github.com/WisconsinAIVision/UniversalFakeDetect','revision':REV,'files':{}}
for remote,p in files.items():
 r=requests.get(ROOT+remote,timeout=40);r.raise_for_status();p.write_bytes(r.content);meta['files'][remote]=hashlib.sha256(r.content).hexdigest()
sha='b8cca3fd41ae0c99ba7e8951adf17d267cdb84cd88be6f7c2e0eca1737a03836';url=f'https://openaipublic.azureedge.net/clip/models/{sha}/ViT-L-14.pt';p=CACHE/'ViT-L-14.pt'
def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
if not p.exists() or digest(p)!=sha:
 tmp=p.with_suffix('.partial')
 import concurrent.futures,os
 probe=requests.get(url,headers={'Range':'bytes=0-0'},timeout=30)
 assert probe.status_code==206
 total=int(probe.headers['Content-Range'].split('/')[-1]);offset=0  # Restart incomplete parallel downloads; file size alone cannot prove complete ranges.
 assert offset<=total
 fd=os.open(tmp,os.O_RDWR|os.O_CREAT|os.O_TRUNC)
 def part(bounds):
  first,last=bounds
  response=requests.get(url,headers={'Range':f'bytes={first}-{last}'},timeout=(30,90))
  response.raise_for_status();assert response.status_code==206
  assert response.headers['Content-Range']==f'bytes {first}-{last}/{total}'
  assert len(response.content)==last-first+1
  assert os.pwrite(fd,response.content,first)==len(response.content)
  return len(response.content)
 spans=[(i,min(i+8*1024*1024,total)-1) for i in range(offset,total,8*1024*1024)]
 try:
  with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
   done=offset;lastlog=offset
   for size in pool.map(part,spans):
    done+=size
    if done-lastlog>=100*1024*1024:print('CLIP downloaded MiB',done//1024//1024,flush=True);lastlog=done
 finally:os.close(fd)
 assert digest(tmp)==sha,'Checkpoint hash mismatch'
 tmp.replace(p)
meta['clip_url']=url;meta['clip_sha256']=sha
(BASE/'provenance.json').write_text(json.dumps(meta,indent=2));print('Official source and weights verified',flush=True)
