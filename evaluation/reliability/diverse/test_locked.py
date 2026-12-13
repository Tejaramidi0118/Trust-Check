from features import *
import copy
lock=read(B/'locked.json')
cp=cache/'diverse-head.safetensors'
assert sha(cp.read_bytes())==lock['head_sha256']
original_head=get_model().head
new=copy.deepcopy(original_head)
new.load_state_dict(load_file(str(cp)))
old=copy.deepcopy(original_head)
old.load_state_dict(load_file(str(cache/'adapted-head.safetensors')))
heads={'original':(original_head,0.),'previous':(old,float(torch.logit(torch.tensor(.92)))),'diverse':(new,lock['logit_threshold'])}
external=[dict(path=str(E/'readiness/data/ai2k'/r['sha256']),fake=r['fake'],sha256=r['sha256']) for r in read(B/'external.json')['results']]
local=[dict(path=str(E.parents[1]/'1.Image Testing'/r['name']),fake=int(r['expected_fake']),sha256=r['sha256'],name=r['name']) for r in read(R/'image-recheck.json')['results'][:4]]
for key,rows in [('folder',local),('forenroute',original(['diverse-holdout.json'])),('ai2k',external)]:
    out=B/(key+'-results.json')
    if out.exists():raise RuntimeError('Refusing to overwrite '+str(out))
    x=features(rows,'dec13-'+key)
    y=torch.tensor([r['fake'] for r in rows],dtype=torch.bool)
    metrics={}
    for name,(head,t) in heads.items():
        with torch.no_grad():logits=head(x).squeeze(-1)
        assert torch.isfinite(logits).all()
        flags=logits>=t
        tp=flags[y].sum(0).tolist()
        fp=flags[~y].sum(0).tolist()
        metrics[name]=dict(tp=tp,fp=fp,passes=all(i>=.7*int(y.sum()) and j<=.05*int((~y).sum()) for i,j in zip(tp,fp)) if key!='folder' else None)
        for i,row in enumerate(rows):row[name]=dict(scores=logits[i].sigmoid().tolist(),flags=flags[i].tolist())
    for r in rows:r.pop('path')
    out.write_text(json.dumps(dict(head=lock['head_sha256'],views=lock['views'],metrics=metrics,results=rows),indent=2))
    print(key,metrics,flush=True)
    if key=='folder':print([(r['name'],r['diverse']['flags']) for r in rows],flush=True)
