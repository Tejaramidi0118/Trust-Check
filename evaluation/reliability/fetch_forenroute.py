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
confirm = '--confirm' in sys.argv
excluded = {x['sha256'] for x in json.loads((base/'forenroute-manifest.json').read_text())['results']} if confirm else set()
rng=random.Random(20261214 if confirm else 20261213)
chosen=[]
for label in (0,1):
    pool=[x for x in rows if x['sha256'] not in excluded and int(x['class_label'])==label and x['image_path'] in files and min(int(x['width']),int(x['height']))>=384 and files[x['image_path']].file_size<=1200000]
    print(label,len(pool),flush=True)
    chosen.extend(rng.sample(pool,60))
assert len({x['sha256'] for x in chosen})==120
assert sum(files[x['image_path']].compress_size+512 for x in chosen)<75*1024**2
def fetch(x):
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
with ThreadPoolExecutor(5) as pool:
    results=[]
    for row in pool.map(fetch,chosen):
        results.append(row)
        if len(results)%20==0:print(len(results),flush=True)
(base/('confirmation.json' if confirm else 'forenroute-manifest.json')).write_text(json.dumps(dict(revision=rev,results=results),indent=2))
