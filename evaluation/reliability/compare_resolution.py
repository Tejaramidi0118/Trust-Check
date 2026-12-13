"""Compare fixed detectors without fitting on external images or project examples."""
import io, json, hashlib, copy
from pathlib import Path
from PIL import Image, ImageOps
import torch, timm
from torchvision import transforms as T
from safetensors.torch import load_file
base=Path(__file__).resolve().parent
ev=base.parent
candidate=json.loads((base/'candidate.json').read_text())
torch.set_num_threads(4)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
cp=Path(json.loads((ev/'community/provenance384.json').read_text())['checkpoint'])
head=ev/'readiness/model-cache/reliability/adapted-head.safetensors'
assert sha(cp)==candidate['backbone_sha256'] and sha(head)==candidate['head_sha256']
model=timm.create_model('vit_small_patch16_384.augreg_in21k_ft_in1k',pretrained=False,num_classes=1).eval()
model.load_state_dict({k.removeprefix('vit.'):v for k,v in load_file(str(cp)).items()})
adapted=copy.deepcopy(model.head)
adapted.load_state_dict(load_file(str(head)))
normal=T.Compose([T.ToTensor(),T.Normalize([.485,.456,.406],[.229,.224,.225])])
crop=T.Compose([T.Resize(440),T.CenterCrop(384)])
def evaluate(rows):
    for start in range(0,len(rows),4):
        group=rows[start:start+4]
        views=[]
        for row in group:
            path=Path(row['path'])
            assert sha(path)==row['sha256']
            with Image.open(path) as pic:
                row['format']=pic.format
                im=ImageOps.exif_transpose(pic).convert('RGB')
            buf=io.BytesIO()
            im.save(buf,format='JPEG',quality=80)
            buf.seek(0)
            views.extend([normal(crop(im)),normal(im.resize((384,384),Image.Resampling.BILINEAR)),normal(crop(Image.open(buf).convert('RGB')))])
        with torch.inference_mode():
            features=model.forward_head(model.forward_features(torch.stack(views)),pre_logits=True)
            original=model.head(features).sigmoid().reshape(-1,3).tolist()
            tuned=adapted(features).sigmoid().reshape(-1,3).tolist()
        for row,a,b in zip(group,original,tuned):
            row.pop('path')
            row.update(original=a,adapted=b,flags={'original':a[0]>=.5,'adapted':b[0]>=.92,
                'full_frame':b[1]>=.92,'agreement':min(b)>=.92 and a[0]>=.5})
    return rows
local=evaluate([dict(name=r['sample'],fake=r['expected']=='fake',path=r['path'],sha256=sha(Path(r['path']))) for r in json.loads((ev/'sample-manifest.json').read_text()) if r['kind']=='image'])
for x in local:print(x['name'],x['flags'],flush=True)
external=json.loads((base/'forenroute-manifest.json').read_text())['results']
used={r['sha256'] for f in (ev/'readiness/genimage-manifest.json',ev/'replacements/heldout-manifest.json',base/'fresh-manifest.json') for r in json.loads(f.read_text())['results']}
assert not used.intersection(x['sha256'] for x in external)
results=evaluate([dict(name=r['sample_id'],source=r['source'],fake=bool(int(r['class_label'])),sha256=r['sha256'],path=str(ev/'readiness/data/forenroute'/r['sha256'])) for r in external])
metrics={}
for k in results[0]['flags']:
    tp,fp=[sum(r['flags'][k] for r in results if r['fake']==label) for label in (True,False)]
    metrics[k]=dict(tp=tp,fp=fp,passes=tp>=42 and fp<=3)
print(metrics)
(base/'resolution-results.json').write_text(json.dumps(dict(views=['center','full','jpeg80'],local=local,external=results,metrics=metrics),indent=2))
