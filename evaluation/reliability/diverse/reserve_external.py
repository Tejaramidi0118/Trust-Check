from pathlib import Path
import hashlib,json,requests,random,io
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
B=Path(__file__).resolve().parent
out=B.parents[1]/'readiness/data/ai2k'
out.mkdir(exist_ok=True)
repo='eddyfox8812/ai-vs-real-2k-images'
rev='57609fdb2c9d0893f5bdc7181d09fead498e80e5'
url=f'https://huggingface.co/datasets/{repo}/resolve/{rev}/'
meta=requests.get(url+'ai_vs_real_meta.json',timeout=20).json()
files={x['rfilename']:x for x in requests.get(f'https://huggingface.co/api/datasets/{repo}/revision/{rev}?blobs=true',timeout=20).json()['siblings']}
import sys
cal='--frontier3' in sys.argv
trial=cal or '--comparison' in sys.argv
used={r['name'] for r in json.loads((B/'external.json').read_text())['results']} if trial else set()
if cal:used.update(x['name'] for x in json.loads((B.parent/'comparison/ai2k.json').read_text())['results'])
rng=random.Random(71457 if cal else 81337 if trial else 21373)
n=30 if cal else 80
rows=[]
for label in (0,1):
    group=[x for x in meta if x['img_path'] not in used and x['split']=='test' and x['binary_label']==label and files[x['img_path']]['size']<=750000]
    print(len(group),group[0],flush=True)
    for r in rng.sample(group,n):
        f=files[r['img_path']]
        rows.append(dict(name=r['img_path'],fake=1-label,sha256=f['lfs']['sha256'],size=f['size']))
assert len(set(r['sha256'] for r in rows))==2*n
assert sum(r['size'] for r in rows)<70*1024**2
m=B.parent/'frontier3/ai2k.json' if cal else B.parent/'comparison/ai2k.json' if trial else B/'external.json'
if m.exists():assert json.loads(m.read_text())['results']==rows
else:m.write_text(json.dumps(dict(repo=repo,rev=rev,results=rows),indent=2))
def fetch(r):
    path=out/r['sha256']
    if not path.exists():
        for attempt in range(3):
            try:
                resp=requests.get(url+r['name'],timeout=20)
                resp.raise_for_status()
                assert hashlib.sha256(resp.content).hexdigest()==r['sha256']
                path.write_bytes(resp.content)
                break
            except requests.RequestException:
                if attempt==2:raise
    assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']
    with Image.open(path) as im: im.verify()
with ThreadPoolExecutor(6) as pool:
    for i,_ in enumerate(pool.map(fetch,rows),1):
        if i%40==0:print(i,flush=True)
