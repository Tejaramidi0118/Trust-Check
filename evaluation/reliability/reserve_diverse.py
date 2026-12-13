"""Fetch bounded, hash-checked originals without extracting the full archive."""
import sys, io, json, random, hashlib, zipfile, requests, zlib, struct
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
base=Path(__file__).resolve().parent
out=base.parent/'readiness/data/forenroute'
out.mkdir(exist_ok=True)
rev='cf26e942e5c2aeb1f1970246de12107011a6512b'
url=f'https://huggingface.co/datasets/broken-ice/ForenRoute-Data/resolve/{rev}/'
def part(start,end):
    with requests.get(url+'test.zip',headers={'Range':f'bytes={start}-{end}'},timeout=22,stream=True) as r:
        if r.status_code!=206 or r.headers.get('Content-Range')!=f'bytes {start}-{end}/625693907':
            raise ValueError(f'Invalid byte range {r.status_code}')
        return r.content
tail=part(625693907-400000,625693906)
files={i.filename:i for i in zipfile.ZipFile(io.BytesIO(tail)).infolist()}
r=requests.get(url+'annotations/test_combined.jsonl',timeout=25)
r.raise_for_status()
rows=[json.loads(line) for line in r.content.splitlines()]
excluded={r['sha256'] for f in ['forenroute-manifest.json','confirmation.json','fresh-manifest.json','../readiness/genimage-manifest.json','../replacements/heldout-manifest.json','image-recheck.json'] for r in json.loads((base/f).read_text())['results']}
cal='--frontier3' in sys.argv
trial=cal or '--comparison' in sys.argv
if trial: excluded.update(x['sha256'] for x in json.loads((base/'diverse-holdout.json').read_text())['results'])
if cal: excluded.update(x['sha256'] for x in json.loads((base/'comparison/forenroute.json').read_text())['results'])
rng=random.Random(784613 if cal else 51137 if trial else 20261217)
chosen=[]
for label in (0,1):
    pool=[x for x in rows if x['sha256'] not in excluded and int(x['class_label'])==label and x['image_path'] in files and min(int(x['width']),int(x['height']))>=384 and files[x['image_path']].file_size<=1200000]
    print(label,len(pool),flush=True)
    chosen.extend(rng.sample(pool,100))
assert len({x['sha256'] for x in chosen})==200
assert sum(files[x['image_path']].compress_size+512 for x in chosen)<100*1024**2
manifest=base/('frontier3/forenroute.json' if cal else 'comparison/forenroute.json' if trial else 'diverse-holdout.json')
selection=[{k:x[k] for k in ['sample_id','sha256','source','class_label','forensics_domain','height','width']} for x in chosen]
if manifest.exists(): assert json.loads(manifest.read_text())['results']==selection
else: manifest.write_text(json.dumps(dict(revision=rev,results=selection),indent=2))
print('reserved',len(selection),flush=True)
def fetch_one(x):
    info=files[x['image_path']]
    path=out/x['sha256']
    if not path.exists():
        start=info.header_offset+625693907-400000
        buf=part(start,start+info.compress_size+511)
        assert buf[:4]==b'PK\x03\x04'
        offset=30+sum(struct.unpack_from('<HH',buf,26))
        raw=buf[offset:offset+info.compress_size]
        if info.compress_type==8:raw=zlib.decompress(raw,-15)
        assert hashlib.sha256(raw).hexdigest()==x['sha256']
        path.write_bytes(raw)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==x['sha256']
    with Image.open(path) as im: im.verify()
    return {k:x[k] for k in ['sample_id','sha256','source','class_label','forensics_domain','height','width']}
def fetch(x):
    for i in range(3):
        try:return fetch_one(x)
        except (requests.RequestException,ValueError):
            if i==2:raise
with ThreadPoolExecutor(7) as pool:
    results=[]
    for row in pool.map(fetch,chosen):
        results.append(row)
        if len(results)%20==0:print(len(results),flush=True)
assert results==selection
