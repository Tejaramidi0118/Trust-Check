from pathlib import Path
import sys,hashlib,json,time
B=Path(__file__).resolve().parent
R=B.parent
E=R.parent
sys.path.insert(0,str(R/'comparison'))
from benchmark import read,check,load,jpeg,data,torch,T,Image,ImageOps
lock=read(B/'locked.json')
assert lock['model']==read(R/'comparison/model.safetensors.json')['revision']
def predict(s):
    if s<lock['real_below']:return 'Likely real'
    if s>lock['ai_above']:return 'Likely AI'
    return 'Inconclusive'
def inputs(group):
    if group=='folder':return data(group)
    manifest=B/(group+'.json')
    check(manifest,lock['fresh_manifests'][group])
    folder=E/'readiness/data'/('web-sample' if group=='web' else group)
    return [(x.get('name',x.get('sample_id')),int(x.get('class_label',x.get('fake'))),x['sha256'],folder/x['sha256']) for x in read(manifest)['results']]
def verify():
    old=[Path(r['path']) for file in [E/'readiness/genimage-manifest.json',E/'replacements/heldout-manifest.json',R/'fresh-manifest.json'] for r in read(file)['results']]
    for file in ['confirmation','forenroute-manifest','diverse-holdout','comparison/forenroute','diverse/external','comparison/ai2k']:
        sub='ai2k' if file in ['diverse/external','comparison/ai2k'] else 'forenroute'
        old.extend(E/'readiness/data'/sub/r['sha256'] for r in read(R/(file+'.json'))['results'])
    old.extend(r[3] for r in inputs('folder'))
    def fingerprint(p):
        with Image.open(p) as im:
            im.draft('L',(40,40))
            a=ImageOps.exif_transpose(im).convert('L').resize((17,16))
            return int(''.join('1' if a.getpixel((i,j))>a.getpixel((i+1,j)) else '0' for j in range(16) for i in range(16)),2)
    seen=[fingerprint(p) for p in old]
    hashes={hashlib.sha256(p.read_bytes()).hexdigest() for p in old}
    excluded={}
    for group in ['forenroute','ai2k','web']:
        for key,y,d,p in inputs(group):
            check(p,d)
            h=fingerprint(p)
            dist=min((h^v).bit_count() for v in seen)
            if d in hashes or dist<=12:excluded[d]=dict(group=group,key=key,distance=dist)
            hashes.add(d);seen.append(h)
    print('previous',len(old),'excluded',len(excluded),flush=True)
    (B/'audit.json').write_text(json.dumps(dict(previous=len(old),excluded=excluded),indent=2))
    return excluded
def run():
    excluded=verify()
    model,standard,prep=load('frontier')
    device='mps' if torch.backends.mps.is_available() else 'cpu'
    torch.set_num_threads(4)
    model.eval().to(device)
    for group in ['folder','forenroute','ai2k','web']:
        result=[]
        rows=[x for x in inputs(group) if x[2] not in excluded]
        for pos in range(0,len(rows),3):
            batch=rows[pos:pos+3];views=[]
            for key,y,d,p in batch:
                check(p,d)
                with Image.open(p) as im:im=ImageOps.exif_transpose(im).convert('RGB')
                small=T.Resize(256)(im)
                views.extend(prep(x) for x in (im,jpeg(im,40),small,jpeg(small,65)))
            with torch.inference_mode(): z=model(torch.stack(views).to(device)).reshape(-1,4).cpu()
            assert torch.isfinite(z).all()
            for (key,y,d,p),scores in zip(batch,z.tolist()):
                result.append(dict(key=key,fake=y,sha256=d,logits=scores,labels=list(map(predict,scores)),default_ai=[s>=standard for s in scores]))
        out=B/(group+'-scores.json')
        doc=dict(device=device,config=hashlib.sha256((B/'locked.json').read_bytes()).hexdigest(),results=result)
        if out.exists():assert read(out)==doc
        else:out.write_text(json.dumps(doc,indent=2))
        print(group,len(result),[x['labels'][0] for x in result] if group=='folder' else '',flush=True)
if __name__=='__main__':run()
