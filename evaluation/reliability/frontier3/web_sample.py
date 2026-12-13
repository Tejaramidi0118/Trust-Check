from pathlib import Path
import requests,io,hashlib,json,random
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
B=Path(__file__).resolve().parent
dest=B.parents[1]/'readiness/data/web-sample'
dest.mkdir(exist_ok=True)
repo='LuckyCow/Ai_vs_real_web_images'
rev='5dd319b18730000d23bdd9374c929319a3f53275'
rng=random.Random(87125)
rows=[]
for group in ['ai','real']:
    pool=[]
    for shard in ['0000','0001','0002','0003']:
        r=requests.get(f'https://huggingface.co/api/datasets/{repo}/tree/{rev}/{group}/{shard}',timeout=15)
        if r.status_code==404:continue
        r.raise_for_status()
        pool.extend(x for x in r.json() if 'lfs' in x and 12000<=x['size']<=350000 and x['path'].lower().endswith(('.png','.jpg','.jpeg')))
    rng.shuffle(pool)
    selected={}
    for x in pool:
        topic=x['path'].split('/')[-1].split('_')[0]
        if topic not in selected:selected[topic]=x
    print(group,len(pool),len(selected),flush=True)
    for x in rng.sample(list(selected.values()),80):
        rows.append(dict(name=x['path'],fake=int(group=='ai'),sha256=x['lfs']['oid']))
assert len({x['sha256'] for x in rows})==160
p=B/'web.json'
if p.exists():assert json.loads(p.read_text())['results']==rows
else:p.write_text(json.dumps(dict(repo=repo,rev=rev,results=rows),indent=2))
def download(x):
    file=dest/x['sha256']
    for i in range(3):
        try:
            if not file.exists():
                resp=requests.get(f"https://huggingface.co/datasets/{repo}/resolve/{rev}/"+x['name'],timeout=20)
                resp.raise_for_status()
                assert hashlib.sha256(resp.content).hexdigest()==x['sha256']
                file.write_bytes(resp.content)
            with Image.open(file) as im:im.verify()
            return
        except requests.RequestException:
            if i==2:raise
with ThreadPoolExecutor(5) as ex:
    for i,_ in enumerate(ex.map(download,rows),1):
        if i%40==0:print(i,flush=True)
