"""Fit only on prior comparison scores. Never access fresh scores or folder labels."""
import json,hashlib,math
from pathlib import Path
B=Path(__file__).resolve().parent
C=B.parent/'comparison'
def read(p):return json.loads(p.read_text())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
overlap=read(C/'overlap.json')
skip={i-overlap['previous'] for i,j,d in overlap['pairs']}
lower=[];upper=[];files={}
offset=0
for group in ('forenroute','ai2k'):
    file=C/f'frontier-{group}.json'
    files[file.name]=digest(file)
    results=read(file)['results']
    for j in range(4):
        real,ai=[sorted(x['logits'][j] for i,x in enumerate(results) if x['fake']==k and i+offset not in skip) for k in (0,1)]
        # Maximize coverage subject to <=4% opposite-label errors per class, source and view.
        lower.append(ai[len(ai)*4//100])
        upper.append(real[-1-len(real)*4//100])
    offset+=len(results)
lo,hi=min(lower),max(upper)
assert lo<hi
config=dict(model=read(C/'model.safetensors.json')['revision'],real_below=lo,ai_above=hi,otherwise='Inconclusive',
    calibration_files=files,calibration_images=offset-len(skip),max_wrong_per_calibration_stratum=.04,
    gates='For each source and view: real specificity >=95%, AI recall >=90%; report correct real rate and inconclusive rates separately.',
    fresh_manifests={n:digest(B/(n+'.json')) for n in ['forenroute','ai2k','web']})
p=B/'locked.json'
if p.exists():assert read(p)==config
else:p.write_text(json.dumps(config,indent=2))
print(lo,hi,offset-len(skip))
