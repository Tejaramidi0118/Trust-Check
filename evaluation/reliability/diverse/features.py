import hashlib, io, json, sys
from pathlib import Path
import torch,timm
from PIL import Image,ImageOps
from torchvision import transforms as T
from safetensors.torch import load_file
B=Path(__file__).resolve().parent
R=B.parent
E=R.parent
cache=E/'readiness/model-cache/reliability'
def read(p):return json.loads(p.read_text())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def get_model():
    cp=Path(read(E/'community/provenance384.json')['checkpoint'])
    assert sha(cp.read_bytes())==read(R/'candidate.json')['backbone_sha256']
    torch.set_num_threads(4)
    m=timm.create_model('vit_small_patch16_384.augreg_in21k_ft_in1k',pretrained=False,num_classes=1).eval()
    m.load_state_dict({k.removeprefix('vit.'):v for k,v in load_file(str(cp)).items()})
    return m
def jpeg(im,q):
    buf=io.BytesIO()
    im.save(buf,'JPEG',quality=q)
    return Image.open(io.BytesIO(buf.getvalue())).convert('RGB')
def features(rows,key,train=False):
    path=cache/(key+'.pt')
    sig=sha(json.dumps([r['sha256'] for r in rows]).encode()+Path(__file__).read_bytes())
    if path.exists():
        item=torch.load(path,weights_only=True)
        if item['sig']==sig:return item['x']
    model=get_model()
    transform=T.Compose([T.Resize(440),T.CenterCrop(384),T.ToTensor(),T.Normalize([.485,.456,.406],[.229,.224,.225])])
    chunks=[]
    for pos in range(0,len(rows),2):
        batch=[]
        for row in rows[pos:pos+2]:
            raw=Path(row['path']).read_bytes()
            assert sha(raw)==row['sha256']
            im=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB')
            small=T.Resize(256)(im)
            views=[im,jpeg(im,40),small,jpeg(small,65)]
            if train:views.extend([jpeg(im,75),jpeg(im,28)])
            batch.extend(map(transform,views))
        with torch.inference_mode():
            x=model.forward_head(model.forward_features(torch.stack(batch)),pre_logits=True)
            chunks.append(x.reshape(-1,len(views),384).clone())
        if pos%50==0:print(key,pos,len(rows),flush=True)
    x=torch.cat(chunks)
    assert torch.isfinite(x).all()
    torch.save(dict(x=x,sig=sig),path)
    return x
def original(names):
    return [dict(path=str(E/'readiness/data/forenroute'/r['sha256']),sha256=r['sha256'],fake=int(r['class_label']),source=r['source']) for name in names for r in read(R/name)['results']]
if __name__=='__main__':
    rows=original(['forenroute-manifest.json','confirmation.json'])
    assert not {r['sha256'] for r in rows}.intersection(r['sha256'] for r in original(['diverse-holdout.json']))
    features(rows,'diverse-train',True)
