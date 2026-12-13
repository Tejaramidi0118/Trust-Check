"""Exploratory adapted head check on consumed confirmation set, threshold 0.92. Require >=42/60 hits and <=3/60 false flags per view."""
import io, json, hashlib
from pathlib import Path
from PIL import Image, ImageOps
import torch, timm
from torchvision import transforms as T
from safetensors.torch import load_file
base=Path(__file__).resolve().parent
ev=base.parent
cp=Path(json.loads((ev/'community/provenance384.json').read_text())['checkpoint'])
assert hashlib.sha256(cp.read_bytes()).hexdigest()==json.loads((base/'candidate.json').read_text())['backbone_sha256']
rows=json.loads((base/'confirmation.json').read_text())['results']
used={r['sha256'] for f in [base/'forenroute-manifest.json',base/'fresh-manifest.json',ev/'readiness/genimage-manifest.json',ev/'replacements/heldout-manifest.json'] for r in json.loads(f.read_text())['results']}
assert len({r['sha256'] for r in rows}-used)==120
assert sum(int(x['class_label']) for x in rows)==60
torch.set_num_threads(4)
model=timm.create_model('vit_small_patch16_384.augreg_in21k_ft_in1k',pretrained=False,num_classes=1).eval()
model.load_state_dict({k.removeprefix('vit.'):v for k,v in load_file(str(cp)).items()})
head=ev/'readiness/model-cache/reliability/adapted-head.safetensors'
assert hashlib.sha256(head.read_bytes()).hexdigest()==json.loads((base/'candidate.json').read_text())['head_sha256']
model.head.load_state_dict(load_file(str(head)))
transform=T.Compose([T.Resize(440),T.CenterCrop(384),T.ToTensor(),T.Normalize([.485,.456,.406],[.229,.224,.225])])
for start in range(0,120,4):
    batch=rows[start:start+4]
    views=[]
    for row in batch:
        raw=(ev/'readiness/data/forenroute'/row['sha256']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==row['sha256']
        im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
        buf=io.BytesIO()
        im.save(buf,format='JPEG',quality=40)
        buf.seek(0)
        views.extend([transform(im), transform(Image.open(buf).convert('RGB')),transform(T.Resize(256)(im))])
    with torch.inference_mode():
        scores=model(torch.stack(views)).sigmoid().reshape(-1,3)
    assert torch.isfinite(scores).all()
    for r,values in zip(batch,scores.tolist()):r['scores']=dict(zip(['original','jpeg40','resize256'],values))
metrics={}
for name in rows[0]['scores']:
    tp,fp=[sum(r['scores'][name]>=.92 for r in rows if int(r['class_label'])==label) for label in (1,0)]
    metrics[name]=dict(tp=tp,fp=fp,passes=tp>=42 and fp<=3)
print(metrics)
(base/'compression-exploration.json').write_text(json.dumps(dict(threshold=.92,metrics=metrics,results=rows),indent=2))
