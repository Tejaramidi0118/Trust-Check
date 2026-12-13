"""One frozen-backbone adaptation experiment; never tunes on fresh final data."""
import hashlib, io, json, random, time
from pathlib import Path
import torch, timm
from PIL import Image
from safetensors.torch import load_file, save_file
from torchvision import transforms as T
B=Path(__file__).resolve().parent; E=B.parent
assert (B/'fresh-ids.json').exists(), 'Reserve final IDs first'
seed=20261201;random.seed(seed);torch.manual_seed(seed);torch.set_num_threads(4)
p=json.loads((E/'community/provenance384.json').read_text())
assert hashlib.sha256(Path(p['checkpoint']).read_bytes()).hexdigest()==p['checkpoint_sha256']
model=timm.create_model('vit_small_patch16_384.augreg_in21k_ft_in1k',pretrained=False,num_classes=1).eval()
model.load_state_dict({k.removeprefix('vit.'):v for k,v in load_file(p['checkpoint']).items()},strict=True)
head=torch.nn.Linear(model.num_features,1);head.load_state_dict(model.head.state_dict());model.reset_classifier(0)
for param in model.parameters():param.requires_grad_(False)
transform=T.Compose([T.Resize(440),T.CenterCrop(384),T.ToTensor(),T.Normalize([.485,.456,.406],[.229,.224,.225])])
variants=['original','jpeg_quality40','resize128','screenshot']
cache=E/'readiness/model-cache/reliability';cache.mkdir(exist_ok=True)
def features(rows,name):
 path=cache/f'{name}-features.pt'
 signature=hashlib.sha256(json.dumps([(r['sha256'],r['expected_fake']) for r in rows]).encode()).hexdigest()
 if path.exists():
  saved=torch.load(path,weights_only=True);assert saved['signature']==signature
  return saved['features'],saved['labels']
 fs=[];ys=[]
 for variant in variants:
  for pos in range(0,len(rows),8):
   batch=rows[pos:pos+8];ims=[]
   for r in batch:
    raw=Path(r['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256']
    im=Image.open(io.BytesIO(raw)).convert('RGB')
    if variant=='jpeg_quality40':
     buf=io.BytesIO();im.save(buf,format='JPEG',quality=40);buf.seek(0);im=Image.open(buf).convert('RGB')
    elif variant=='resize128':im.thumbnail((128,128),Image.Resampling.LANCZOS)
    elif variant=='screenshot':
     im.thumbnail((480,480),Image.Resampling.LANCZOS);canvas=Image.new('RGB',(640,640),'white');canvas.paste(im,((640-im.width)//2,(640-im.height)//2));im=canvas
    ims.append(transform(im))
   with torch.inference_mode():fs.append(model(torch.stack(ims)).clone())
   ys.extend(float(r['expected_fake']) for r in batch)
  print(name,variant,'features ready',flush=True)
 x=torch.cat(fs);y=torch.tensor(ys).reshape(-1,1)
 torch.save({'signature':signature,'features':x,'labels':y},path)
 return x,y
train=json.loads((E/'readiness/genimage-manifest.json').read_text())['results']
val=json.loads((E/'replacements/heldout-manifest.json').read_text())['results']
assert not {r['sha256'] for r in train}&{r['sha256'] for r in val}
x,y=features(train,'train');vx,vy=features(val,'development')
optimizer=torch.optim.AdamW(head.parameters(),lr=.001,weight_decay=.01)
for epoch in range(40):
 for ix in torch.randperm(len(x)).split(128):
  optimizer.zero_grad();loss=torch.nn.functional.binary_cross_entropy_with_logits(head(x[ix]),y[ix]);loss.backward();optimizer.step()
head.eval();save_file(head.state_dict(),str(cache/'adapted-head.safetensors'))
def assess(x,y,n):
 with torch.no_grad():scores=head(x).sigmoid().flatten()
 out={}
 for i,v in enumerate(variants):
  pred=scores[i*n:(i+1)*n]>=.5;truth=y[i*n:(i+1)*n].flatten().bool()
  tp=int((pred&truth).sum());fp=int((pred&~truth).sum());real=int((~truth).sum());fake=int(truth.sum())
  out[v]={'tp':tp,'fp':fp,'tn':real-fp,'fn':fake-tp,'fake_recall':tp/fake,'real_fpr':fp/real,'passes':tp/fake>=.7 and fp/real<=.05}
 return out,scores.tolist()
metrics,scores=assess(vx,vy,len(val))
report={'seed':seed,'model':p['model'],'revision':p['revision'],'training':'frozen backbone, linear head only; 40 epochs AdamW .001 wd .01','development':metrics,'development_scores':scores,'final_status':'not opened: development gate failed'}
(B/'image-adaptation.json').write_text(json.dumps(report,indent=2));print(json.dumps(metrics),flush=True)
if all(m['passes'] for m in metrics.values()):
 final_path=B/'fresh-manifest.json'
 if not final_path.exists():
  report['final_status']='pending: development passed; final download incomplete'
 else:
  final=json.loads(final_path.read_text())['results'];assert not {r['sha256'] for r in final}&{r['sha256'] for r in train+val}
  fx,fy=features(final,'final');report['final'],report['final_scores']=assess(fx,fy,len(final));report['final_status']='consumed once; do not tune on this set'
 (B/'image-adaptation.json').write_text(json.dumps(report,indent=2))
print('Experiment complete',flush=True)
