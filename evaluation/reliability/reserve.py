import json, random, hashlib, time, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
http=requests.Session()
http.mount("https://",HTTPAdapter(max_retries=Retry(total=3,backoff_factor=1,status_forcelist=[502,503,504],respect_retry_after_header=False)))
B=Path(__file__).resolve().parent; E=B.parent
out=B/'fresh-manifest.json'
if out.exists():
 print('Fresh manifest already exists; refusing to resample.');raise SystemExit
previous=[r for f in [E/'readiness/genimage-manifest.json',E/'replacements/heldout-manifest.json'] for r in json.loads(f.read_text())['results']]
used_ids={r['row_index'] for r in previous}; used_hash={r['sha256'] for r in previous}; groups={}
for p in sorted((E/'readiness/data/genimage-row-cache').glob('*.json')):
 if p.name.startswith('._'):continue
 for row in json.loads(p.read_text()):
  if row['row_idx'] not in used_ids:groups.setdefault(row['row']['generator'],{})[row['row_idx']]=row
ids_path=B/'fresh-ids.json'
lookup={idx:row for group in groups.values() for idx,row in group.items()}
if ids_path.exists():
 chosen=[lookup[idx] for idx in json.loads(ids_path.read_text())]
else:
 rng=random.Random(20261201);chosen=[]
 for g,rows in sorted(groups.items()):chosen+=rng.sample(list(rows.values()),200 if g=='nature' else 25)
 ids_path.write_text(json.dumps([r['row_idx'] for r in chosen]))
assert len(chosen)==400 and len({r['row_idx'] for r in chosen})==400
folder=E/'readiness/data/reliability-final';folder.mkdir(exist_ok=True)
results=[]
refreshed={};lock=threading.Lock()
metadata_cache=folder/'metadata';metadata_cache.mkdir(exist_ok=True)
def fetch(item):
 r=item['row'];p=folder/f"{item['row_idx']}.image"
 if not p.exists():
  offset=(item['row_idx']//100)*100
  with lock:
   cache_file=metadata_cache/f'{offset}.json'
   if offset not in refreshed and cache_file.exists():
    cached=json.loads(cache_file.read_text())
    if time.time()-cached['fetched_at']<600:
     refreshed[offset]={int(k):v for k,v in cached['rows'].items()}
   if offset not in refreshed:
    for attempt in range(3):
     res=http.get('https://datasets-server.huggingface.co/rows',params={'dataset':'naatee/genimage-subset-9','config':'default','split':'test','offset':offset,'length':100},timeout=30)
     if res.status_code!=429:break
     time.sleep(30)
    if not res.ok:raise RuntimeError(f'Benchmark rows HTTP {res.status_code}; frozen IDs unchanged')
    refreshed[offset]={x['row_idx']:x['row'] for x in res.json()['rows']}
    cache_file.write_text(json.dumps({'fetched_at':time.time(),'rows':refreshed[offset]}))
    time.sleep(1)
   fresh=refreshed[offset][item['row_idx']]
  assert fresh['md5']==r['md5'] and fresh['label']==r['label']
  res=http.get(fresh['image']['src'],timeout=30);res.raise_for_status();p.write_bytes(res.content)
 h=hashlib.sha256(p.read_bytes()).hexdigest()
 return {'row_index':item['row_idx'],'path':str(p),'sha256':h,'expected_fake':r['label']==1,'generator':r['generator'],'source_path':r['image_path'],'source_md5':r['md5']}
with ThreadPoolExecutor(max_workers=4) as pool:
 for row in pool.map(fetch,chosen):
  if row['sha256'] in used_hash:raise RuntimeError('Duplicate image; do not silently resample')
  used_hash.add(row['sha256']);results.append(row)
  if len(results)%100==0:print('Reserved',len(results),flush=True)
out.write_text(json.dumps({'dataset':'naatee/genimage-subset-9','revision':'435d4bab5387e8dbd0746f6c63d34c7e8467818f','seed':20261201,'status':'unscored','results':results},indent=2))
