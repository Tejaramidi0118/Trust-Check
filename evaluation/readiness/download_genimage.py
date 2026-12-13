"""Stratified fixed-seed sample from a frozen GenImage test subset via its viewer."""
import concurrent.futures, hashlib, json, random, time, urllib.parse
from pathlib import Path
import requests
from dotenv import load_dotenv
import os
BASE=Path(__file__).resolve().parent
REPO='naatee/genimage-subset-9';REV='435d4bab5387e8dbd0746f6c63d34c7e8467818f'
load_dotenv(BASE.parents[1]/'.env')
headers={'Authorization': 'Bearer '+os.environ['HF_TOKEN']} if os.getenv('HF_TOKEN') else {}
cache=BASE/'data/genimage-row-cache';cache.mkdir(exist_ok=True)
rng=random.Random(20261129)
offsets=[i*960+rng.randrange(920) for i in range(60)]
def rows(offset):
 file=cache/f'{offset}.json'
 if file.exists():return json.loads(file.read_text())
 for attempt in range(5):
  try:
   time.sleep(2.2)
   r=requests.get('https://datasets-server.huggingface.co/rows',params={'dataset':REPO,'config':'default','split':'test','offset':offset,'length':40},headers=headers,timeout=35)
   if r.status_code==429:
    print('Dataset rate limit: cooling down',flush=True);time.sleep(35);continue
   r.raise_for_status();result=r.json()['rows'];file.write_text(json.dumps(result));print('Sample window',offset,flush=True);return result
  except requests.RequestException:
   if attempt==4:raise
   time.sleep(3)
 raise RuntimeError('Dataset API remains rate limited; cached windows preserved')
with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
 candidates=[r for batch in pool.map(rows,offsets) for r in batch]
groups={}
for x in candidates:groups.setdefault(x['row']['generator'],[]).append(x)
print('Candidate counts',{g:len(v) for g,v in groups.items()},flush=True)
selected=[]
for g,items in sorted(groups.items()):
 n=400 if g=='nature' else 50
 if len(items)<n:raise RuntimeError('Insufficient generator coverage: '+g)
 selected+=rng.sample(items,n)
if len(groups)!=9:raise RuntimeError('Missing generator strata')
folder=BASE/'data/genimage';folder.mkdir(exist_ok=True)
def download(x):
 r=x['row'];url=r['image']['src']
 if REV not in url:raise RuntimeError('Dataset viewer revision mismatch')
 data=requests.get(url,timeout=40);data.raise_for_status();raw=data.content
 p=folder/f"{x['row_idx']}.image";p.write_bytes(raw)
 return {'row_index':x['row_idx'],'path':str(p),'expected_fake':r['label']==1,'generator':r['generator'],'class_name':r['class_name'],'source_path':r['image_path'],'source_md5':r['md5'],'download_md5':hashlib.md5(raw).hexdigest(),'sha256':hashlib.sha256(raw).hexdigest(),'source_width':r['width'],'source_height':r['height']}
report={'dataset':REPO,'revision':REV,'split':'test','seed':20261129,'sampling':'60 seeded contiguous 40-row windows spread across test; then 50 per generator + 400 real. Cluster sampling, not fully uniform IID.','results':[]}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for i,row in enumerate(pool.map(download,selected),1):
  report['results'].append(row)
  if i%50==0:print('Downloaded',i,'of',len(selected),flush=True)
  (BASE/'genimage-manifest.json').write_text(json.dumps(report,indent=2))
print('DONE',len(report['results']),'original bytes',sum(r['source_md5']==r['download_md5'] for r in report['results']),flush=True)
