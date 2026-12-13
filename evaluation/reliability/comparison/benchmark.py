"""Local paired, fixed-boundary comparison. No external inference or threshold fitting."""
import sys, json, hashlib, time, io
from pathlib import Path
from PIL import Image, ImageOps
import timm,torch
from torchvision import transforms as T
from safetensors.torch import load_file
B=Path(__file__).resolve().parent
R=B.parent
E=R.parent
cache=E/'readiness/model-cache'
def read(path):return json.loads(path.read_text())
def check(path,digest):
    with path.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==digest
def weights(name):
    p=cache/('trial-'+name)
    check(p,read(B/(name+'.json'))['file']['lfs']['sha256'])
    return p
def load(name):
    if name=='dda':
        from dda import build
        return build(weights('DDA_ckpt.pth')),0.,T.Compose([T.CenterCrop(336),T.ToTensor(),T.Normalize([.48145466,.4578275,.40821073],[.26862954,.26130258,.27577711])])
    m=timm.create_model('vit_small_patch16_384.augreg_in21k_ft_in1k',pretrained=False,num_classes=1)
    if name=='current':
        cp=Path(read(E/'community/provenance384.json')['checkpoint'])
        check(cp,read(R/'candidate.json')['backbone_sha256'])
        m.load_state_dict({k.removeprefix('vit.'):v for k,v in load_file(str(cp)).items()})
        lock=read(R/'diverse/locked.json')
        head=cache/'reliability/diverse-head.safetensors'
        check(head,lock['head_sha256'])
        m.head.load_state_dict(load_file(str(head)))
        threshold=lock['logit_threshold']
    else:
        m.load_state_dict(load_file(str(weights('model.safetensors'))))
        threshold=1.359375
    return m,threshold,T.Compose([T.Resize(440),T.CenterCrop(384),T.ToTensor(),T.Normalize([.485,.456,.406],[.229,.224,.225])])
def data(group):
    if group=='folder':
        return [(r['name'],int(r['expected_fake']),r['sha256'],E.parents[1]/'1.Image Testing'/r['name']) for r in read(R/'image-recheck.json')['results'][:4]]
    return [(r.get('sample_id',r.get('name')),int(r.get('class_label',r.get('fake'))),r['sha256'],E/'readiness/data'/group/r['sha256']) for r in read(B/(group+'.json'))['results']]
def jpeg(im,q):
    buf=io.BytesIO()
    im.save(buf,'JPEG',quality=q)
    return Image.open(io.BytesIO(buf.getvalue())).convert('RGB')
def run(name):
    device='mps' if torch.backends.mps.is_available() else 'cpu'
    torch.set_num_threads(4)
    model,threshold,prep=load(name)
    model.eval().to(device)
    for group in ('folder','forenroute','ai2k'):
        path=B/f'{name}-{group}.json'
        rows=data(group)
        result=read(path) if path.exists() else dict(model=name,threshold=threshold,device=device,views=['original','jpeg40','resize256','resize256_jpeg65'],results=[])
        assert result['threshold']==threshold and [r['sha256'] for r in result['results']]==[r[2] for r in rows[:len(result['results'])]]
        start=time.monotonic()
        step=1 if name=='dda' else 3
        for pos in range(len(result['results']),len(rows),step):
            batch=rows[pos:pos+step]
            inputs=[]
            for _,_,digest,p in batch:
                check(p,digest)
                im=ImageOps.exif_transpose(Image.open(p)).convert('RGB')
                small=T.Resize(256)(im)
                inputs.extend(prep(x) for x in [im,jpeg(im,40),small,jpeg(small,65)])
            with torch.inference_mode():scores=model(torch.stack(inputs).to(device)).reshape(-1,4).cpu()
            assert torch.isfinite(scores).all()
            for (key,label,digest,_),score in zip(batch,scores):
                result['results'].append(dict(key=key,fake=label,sha256=digest,logits=score.tolist(),flags=(score>=threshold).tolist()))
            if pos%15==0 or pos+step>=len(rows):
                path.write_text(json.dumps(result))
                if pos%60==0:print(name,group,pos,round(time.monotonic()-start,1),flush=True)
        print(name,group,[[sum(r['flags'][i] for r in result['results'] if r['fake']==label) for i in range(4)] for label in (1,0)],flush=True)
if __name__=='__main__':
    for arg in sys.argv[1:]:
        assert arg in ['current','frontier','dda']
        run(arg)
