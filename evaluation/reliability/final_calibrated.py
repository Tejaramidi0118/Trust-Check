"""Evaluate frozen calibrated head once on reserved examples; no tuning."""
import hashlib,io,json,math
from pathlib import Path
import torch,timm
from PIL import Image
from torchvision import transforms as T
from safetensors.torch import load_file
B=Path(__file__).resolve().parent;E=B.parent
output=B/'calibrated-final.json'
if output.exists():raise SystemExit('Final report exists; refusing to overwrite final evaluation.')
selection=json.loads((B/'calibration-selection.json').read_text())['selection'];assert selection
threshold=selection['threshold'];torch.set_num_threads(4)
rows=json.loads((B/'fresh-manifest.json').read_text())['results'];assert len(rows)==400
used={r['sha256'] for f in [E/'readiness/genimage-manifest.json',E/'replacements/heldout-manifest.json'] for r in json.loads(f.read_text())['results']}
assert len({r['sha256'] for r in rows})==400 and not used & {r['sha256'] for r in rows}
p=json.loads((E/'community/provenance384.json').read_text());assert hashlib.sha256(Path(p['checkpoint']).read_bytes()).hexdigest()==p['checkpoint_sha256']
model=timm.create_model('vit_small_patch16_384.augreg_in21k_ft_in1k',pretrained=False,num_classes=1).eval();model.load_state_dict({k.removeprefix('vit.'):v for k,v in load_file(p['checkpoint']).items()},strict=True)
headpath=E/'readiness/model-cache/reliability/adapted-head.safetensors';model.head.load_state_dict(load_file(str(headpath)))
transform=T.Compose([T.Resize(440),T.CenterCrop(384),T.ToTensor(),T.Normalize([.485,.456,.406],[.229,.224,.225])])
report={'threshold':threshold,'head_sha256':hashlib.sha256(headpath.read_bytes()).hexdigest(),'scope':'Reserved GenImage viewer-domain final test. Not general real-world validity.','results':[]}
for variant in ['original','jpeg_quality40','resize128','screenshot']:
 for pos in range(0,len(rows),8):
  batch=rows[pos:pos+8];ims=[]
  for r in batch:
   raw=Path(r['path']).read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256'];im=Image.open(io.BytesIO(raw)).convert('RGB')
   if variant=='jpeg_quality40':
    buf=io.BytesIO();im.save(buf,format='JPEG',quality=40);buf.seek(0);im=Image.open(buf).convert('RGB')
   elif variant=='resize128':im.thumbnail((128,128),Image.Resampling.LANCZOS)
   elif variant=='screenshot':
    im.thumbnail((480,480),Image.Resampling.LANCZOS);canvas=Image.new('RGB',(640,640),'white');canvas.paste(im,((640-im.width)//2,(640-im.height)//2));im=canvas
   ims.append(transform(im))
  with torch.inference_mode():scores=model(torch.stack(ims)).sigmoid().flatten().tolist()
  report['results'] += [{**r,'transformation':variant,'score':score} for r,score in zip(batch,scores)]
  output.write_text(json.dumps(report,indent=2))
 print('Final',variant,'complete',flush=True)
def interval(k,n):
 z=1.96;p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;w=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
 return [max(0,c-w),min(1,c+w)]
metrics={}
for v in ['original','jpeg_quality40','resize128','screenshot']:
 sample=[r for r in report['results'] if r['transformation']==v];tp=sum(r['expected_fake'] and r['score']>=threshold for r in sample);fp=sum(not r['expected_fake'] and r['score']>=threshold for r in sample)
 metrics[v]={'tp':tp,'fp':fp,'tn':200-fp,'fn':200-tp,'recall':tp/200,'real_fpr':fp/200,'recall_ci95':interval(tp,200),'fpr_ci95':interval(fp,200),'passes':tp>=140 and fp<=10,'flagged_fraction':(tp+fp)/400}
report['metrics']=metrics;report['status']='complete; final set consumed';output.write_text(json.dumps(report,indent=2));print(json.dumps(metrics),flush=True)
