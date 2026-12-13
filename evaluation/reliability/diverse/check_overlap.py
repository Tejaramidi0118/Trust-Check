from pathlib import Path
import json
from PIL import Image,ImageOps
B=Path(__file__).resolve().parent
R=B.parent
E=R.parent
def rows(p):return json.loads(p.read_text())['results']
def fingerprint(p):
    with Image.open(p) as im:
        im.draft('L',(40,40))
        img=ImageOps.exif_transpose(im).convert('L').resize((17,16))
        return int(''.join('1' if img.getpixel((i,j))>img.getpixel((i+1,j)) else '0' for j in range(16) for i in range(16)),2)
def paths(name):
    return [E/'readiness/data/forenroute'/r['sha256'] for r in rows(R/name)]
past=[r['path'] for p in [E/'readiness/genimage-manifest.json',E/'replacements/heldout-manifest.json',R/'fresh-manifest.json'] for r in rows(p)]+paths('confirmation.json')+paths('forenroute-manifest.json')
allpaths=past+paths('diverse-holdout.json')+[E/'readiness/data/ai2k'/r['sha256'] for r in rows(B/'external.json')]+[E.parents[1]/'1.Image Testing'/r['name'] for r in rows(R/'image-recheck.json')[:4]]
hashes=[fingerprint(p) for p in allpaths]
pairs=[]
for i in range(len(past),len(hashes)):
    for j in range(i):
        d=(hashes[i]^hashes[j]).bit_count()
        if d<=12:pairs.append((i,j,d))
print(len(past),len(hashes),len(pairs),pairs[:10])
(B/'overlap.json').write_text(json.dumps(dict(previous=len(past),total=len(hashes),dhash_bits=256,max_distance=12,pairs=pairs)))
