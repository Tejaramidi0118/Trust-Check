"""Pinned Community Forensics ViT-S/16; official test transforms on local CPU."""
import argparse,hashlib,io,json,random,resource,time
from pathlib import Path
import torch,timm
from torchvision import transforms as T
from safetensors.torch import load_file
from PIL import Image
BASE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--variant',type=int,choices=[224,384],default=224);p.add_argument('--manifest',default=str(BASE.parent/'readiness/genimage-manifest.json'));p.add_argument('--output',default=str(BASE/'regression.json'));p.add_argument('--robustness',action='store_true');a=p.parse_args()
torch.set_num_threads(4)
prov=json.loads((BASE/('provenance384.json' if a.variant==384 else 'provenance.json')).read_text());checkpoint=Path(prov['checkpoint']);assert hashlib.sha256(checkpoint.read_bytes()).hexdigest()==prov['checkpoint_sha256']
# All parameters come from the complete fine-tuned checkpoint; no redundant ImageNet download.
model=timm.create_model(f'vit_small_patch16_{a.variant}.augreg_in21k_ft_in1k',pretrained=False,num_classes=1).eval()
state=load_file(str(checkpoint));assert all(k.startswith('vit.') for k in state)
model.load_state_dict({k.removeprefix('vit.'):v for k,v in state.items()},strict=True)
transform=T.Compose([T.Resize(440 if a.variant==384 else 256),T.CenterCrop(a.variant),T.ToTensor(),T.Normalize([.485,.456,.406],[.229,.224,.225]),T.ConvertImageDtype(torch.float32)])
rows=json.loads(Path(a.manifest).read_text())['results'];assert len({r['sha256'] for r in rows})==len(rows)
if a.robustness:
 rng=random.Random(20261130);rows=sum([rng.sample([r for r in rows if r['expected_fake']==c],50) for c in [False,True]],[])
variants=['jpeg_quality40','resize128','screenshot'] if a.robustness else ['original']
out={'model':prov['model'],'revision':prov['revision'],'code_commit':prov['code_commit'],'manifest':a.manifest,'parameters':sum(p.numel() for p in model.parameters()),'results':[]}
for variant in variants:
 for pos in range(0,len(rows),8):
  batch=rows[pos:pos+8];tensors=[]
  for r in batch:
   im=Image.open(r['path']).convert('RGB')
   if variant=='jpeg_quality40':
    b=io.BytesIO();im.save(b,format='JPEG',quality=40);b.seek(0);im=Image.open(b).convert('RGB')
   elif variant=='resize128':im.thumbnail((128,128),Image.Resampling.LANCZOS)
   elif variant=='screenshot':
    im.thumbnail((480,480),Image.Resampling.LANCZOS);canvas=Image.new('RGB',(640,640),'white');canvas.paste(im,((640-im.width)//2,(640-im.height)//2));im=canvas
   tensors.append(transform(im))
  start=time.perf_counter()
  with torch.inference_mode():scores=model(torch.stack(tensors)).sigmoid().flatten().tolist()
  sec=(time.perf_counter()-start)/len(batch)
  for r,s in zip(batch,scores):out['results'].append({**r,'transformation':variant,'fake_score':s,'batch_seconds_per_image':sec})
  out['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
  Path(a.output).write_text(json.dumps(out,indent=2))
  if pos%80==0:print(variant,len(out['results']),flush=True)
print('Completed',len(out['results']),flush=True)
