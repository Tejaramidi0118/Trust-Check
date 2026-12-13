"""Offline, frozen candidate recheck on project examples and low-resolution CIFAKE."""
import hashlib, io, json, random, subprocess, sys
from pathlib import Path
import torch, timm
from PIL import Image
from safetensors.torch import load_file
from torchvision import transforms as T

base = Path(__file__).resolve().parent
root = base.parents[1]
ready = base.parent / 'readiness'
candidate = json.loads((base/'candidate.json').read_text())
checkpoint = Path(json.loads((base.parent/'community/provenance384.json').read_text())['checkpoint'])
head = ready/'model-cache/reliability/adapted-head.safetensors'
digest = lambda raw: hashlib.sha256(raw).hexdigest()
assert digest(checkpoint.read_bytes()) == candidate['backbone_sha256']
assert digest(head.read_bytes()) == candidate['head_sha256']
torch.set_num_threads(4)
model = timm.create_model('vit_small_patch16_384.augreg_in21k_ft_in1k', pretrained=False, num_classes=1).eval()
model.load_state_dict({k.removeprefix('vit.'):v for k,v in load_file(str(checkpoint)).items()})
model.head.load_state_dict(load_file(str(head)))
transform = T.Compose([T.Resize(440), T.CenterCrop(384), T.ToTensor(), T.Normalize([.485,.456,.406],[.229,.224,.225])])
report = dict(candidate=candidate, results=[])
seen = set()
batch = []
def add(raw, name, expected, group):
    sha = digest(raw)
    assert sha not in seen
    seen.add(sha)
    im = Image.open(io.BytesIO(raw)).convert('RGB')
    batch.append((transform(im),dict(name=name,expected_fake=expected,group=group,sha256=sha,size=im.size)))
def flush():
    if not batch: return
    with torch.inference_mode():
        scores = model(torch.stack([x for x,_ in batch])).sigmoid().flatten().tolist()
    for (_,row),s in zip(batch,scores):
        assert 0 <= s <= 1
        row.update(score=s,flagged=s>=candidate['threshold'])
        report['results'].append(row)
    batch.clear()
for f in sorted((root.parent/'1.Image Testing').glob('*.jp*g')):
    if not f.name.startswith('.'): add(f.read_bytes(),f.name,'ai' in f.stem.lower(),'filename')
flush()
for r in report['results']: print(r['name'],r['size'],round(r['score'],5),r['flagged'],flush=True)
# Use the project's Arrow environment to read the local test split without installing packages.
extract = """
import pyarrow.parquet as pq, json, base64, random, sys
rows=pq.read_table(sys.argv[1]).to_pylist()
rng=random.Random(20261213)
used={r['row_index'] for r in json.load(open(sys.argv[2]))['results']}
for label in [0,1]:
 for i in rng.sample([i for i,r in enumerate(rows) if r['label']==label and i not in used],100):
  print(i,label,base64.b64encode(rows[i]['image']['bytes']).decode())
"""
import base64
samples=subprocess.check_output([root/'backend/.venv/bin/python','-c',extract,ready/'data/cifake-test.parquet',ready/'image-cifake-baseline.json'],text=True)
for line in samples.splitlines():
    idx,label,data=line.split()
    add(base64.b64decode(data),idx,label=='0','CIFAKE')
    if len(batch)==8: flush()
flush()
for expected in (True,False):
    rows=[r for r in report['results'] if r['group']=='CIFAKE' and r['expected_fake']==expected]
    print('expected_fake',expected,'flagged',sum(r['flagged'] for r in rows),'of',len(rows))
(base/'image-recheck.json').write_text(json.dumps(report,indent=2))
