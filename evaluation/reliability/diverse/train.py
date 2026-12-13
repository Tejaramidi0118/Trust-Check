from features import *
from safetensors.torch import save_file
import copy
torch.manual_seed(21373)
torch.set_num_threads(4)
def old(name,file):
    item=torch.load(cache/(name+'-features.pt'),weights_only=True)
    rows=read(file)['results']
    assert item['signature']==sha(json.dumps([(r['sha256'],r['expected_fake']) for r in rows]).encode())
    return item['features'].view(4,len(rows),384).transpose(0,1),item['labels'][:len(rows),0],rows
x,y,train=old('train',E/'readiness/genimage-manifest.json')
v,w,dev=old('development',E/'replacements/heldout-manifest.json')
rows=original(['forenroute-manifest.json','confirmation.json'])
a=features(rows,'diverse-train',True)
b=torch.tensor([r['fake'] for r in rows],dtype=torch.float32)
groups=[train+rows[:120],dev+rows[120:],original(['diverse-holdout.json']),read(B/'external.json')['results'],read(R/'image-recheck.json')['results'][:4],read(R/'fresh-manifest.json')['results']]
allrows=sum(groups,[])
assert len(set(r['sha256'] for r in allrows))==len(allrows)
init=get_model().head.eval()
for p in init.parameters():p.requires_grad_(False)
def loss(h,xx,yy):
    logits=h(xx).squeeze(-1)
    return torch.nn.functional.binary_cross_entropy_with_logits(logits,yy[:,None].expand_as(logits))
def assess(h):
    with torch.no_grad():
        pos=[];neg=[]
        for xx,yy in [(v,w),(a[120:],b[120:])]:
            scores=h(xx).squeeze(-1)
            pos.extend(scores[yy==1].T);neg.extend(scores[yy==0].T)
        # A single cutoff allows at most 3% false alarms on each development view.
        cutoff=max(float(z.sort(descending=True).values[int(.03*len(z))]) for z in neg)+1e-5
        recall=[float((z>=cutoff).float().mean()) for z in pos]
        return cutoff,recall
trials=[]
for weight in [.25,.5,.75]:
    head=copy.deepcopy(init).requires_grad_(True)
    optimizer=torch.optim.AdamW(head.parameters(),lr=.002,weight_decay=.01)
    for step in range(1,151):
        optimizer.zero_grad()
        cost=(1-weight)*loss(head,x,y)+weight*loss(head,a[:120],b[:120])
        cost.backward()
        optimizer.step()
        if step in [25,75,150]:
            t,recall=assess(head)
            trials.append((min(recall)+sum(recall)/len(recall),copy.deepcopy(head),dict(step=step,weight=weight,logit_threshold=t,dev_recall=recall)))
_,best,info=max(trials,key=lambda r:r[0])
target=cache/'diverse-head.safetensors'
save_file(best.state_dict(),str(target))
info.update(head_sha256=sha(target.read_bytes()),train_images=920,dev_images=520,views=['original','jpeg40','resize256','resize256_jpeg65'],gate='>=70% recall and <=5% FPR for every view on each dataset',trials=[r[2].copy() for r in trials])
(B/'locked.json').write_text(json.dumps(info,indent=2))
print(info['step'],info['weight'],info['logit_threshold'],info['dev_recall'])
