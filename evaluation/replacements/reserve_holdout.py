"""Reserve disjoint rows before candidate results are examined."""
import json,random,hashlib,concurrent.futures
from pathlib import Path
import requests
BASE=Path(__file__).resolve().parent;OLD=BASE.parent/'readiness'
used={r['row_index'] for r in json.loads((OLD/'genimage-manifest.json').read_text())['results']};groups={}
for p in sorted((OLD/'data/genimage-row-cache').glob('*.json')):
 if p.name.startswith('._'):continue
 for x in json.loads(p.read_text()):
  if x['row_idx'] not in used:groups.setdefault(x['row']['generator'],[]).append(x)
rng=random.Random(20261130);selected=[]
for g,x in sorted(groups.items()):selected+=rng.sample(x,200 if g=='nature' else 25)
assert len(selected)==400
(BASE/'heldout-ids.json').write_text(json.dumps([x['row_idx'] for x in selected]))
folder=OLD/'data/replacement-holdout';folder.mkdir(exist_ok=True)
def fetch(x):
 r=x['row'];p=folder/f"{x['row_idx']}.image"
 if not p.exists():
  res=requests.get(r['image']['src'],timeout=45);res.raise_for_status();p.write_bytes(res.content)
 raw=p.read_bytes()
 return {'row_index':x['row_idx'],'path':str(p),'expected_fake':r['label']==1,'generator':r['generator'],'source_path':r['image_path'],'source_md5':r['md5'],'sha256':hashlib.sha256(raw).hexdigest(),'download_md5':hashlib.md5(raw).hexdigest()}
report={'dataset':'naatee/genimage-subset-9','revision':'435d4bab5387e8dbd0746f6c63d34c7e8467818f','seed':20261130,'results':[]}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for r in pool.map(fetch,selected):
  report['results'].append(r)
  (BASE/'heldout-manifest.json').write_text(json.dumps(report,indent=2))
  if len(report['results'])%100==0:print('Reserved',len(report['results']),flush=True)
old_hashes={r['sha256'] for r in json.loads((OLD/'genimage-manifest.json').read_text())['results']}
assert not old_hashes & {r['sha256'] for r in report['results']}
assert len({r['sha256'] for r in report['results']})==400
print('Frozen 400 disjoint samples',flush=True)
