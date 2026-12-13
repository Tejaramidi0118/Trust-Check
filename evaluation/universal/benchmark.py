"""Official UniversalFakeDetect visual network/head, CPU and manifest adaptation."""
import argparse,hashlib,io,json,random,resource,sys,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
import torch
BASE=Path(__file__).resolve().parent;CACHE=BASE.parent/'readiness/model-cache/universal'
sys.path.insert(0,str(BASE/'vendor'))
from clip_model import VisionTransformer
p=argparse.ArgumentParser();p.add_argument('--manifest',default=str(BASE.parent/'readiness/genimage-manifest.json'));p.add_argument('--output',default=str(BASE/'regression.json'));p.add_argument('--robustness',action='store_true');args=p.parse_args()
torch.set_num_threads(4)
provenance=json.loads((BASE/'provenance.json').read_text())
assert hashlib.sha256((BASE/'vendor/clip_model.py').read_bytes()).hexdigest()==provenance['files']['models/clip/model.py']
def sha256_file(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
assert sha256_file(CACHE/'ViT-L-14.pt')==provenance['clip_sha256']
assert sha256_file(CACHE/'fc_weights.pth')==provenance['files']['pretrained_weights/fc_weights.pth']
start=time.perf_counter()
# Official OpenAI TorchScript archive, SHA-256 checked by download.py; use its weights only.
archive=torch.jit.load(str(CACHE/'ViT-L-14.pt'),map_location='cpu').eval()
state={k.removeprefix('visual.'):v for k,v in archive.state_dict().items() if k.startswith('visual.')}
del archive
with torch.device('meta'):visual=VisionTransformer(224,14,1024,24,16,768)
visual.load_state_dict(state,strict=True,assign=True);del state
visual=visual.float().eval()
head=torch.nn.Linear(768,1);head.load_state_dict(torch.load(CACHE/'fc_weights.pth',map_location='cpu',weights_only=True),strict=True);head.eval()
mean=torch.tensor([.48145466,.4578275,.40821073])[:,None,None];std=torch.tensor([.26862954,.26130258,.27577711])[:,None,None]
def preprocess(im):
 # Match validate.py's CenterCrop(224), ToTensor(), Normalize: deliberately no resize.
 im=im.convert('RGB');w,h=im.size
 if w<224 or h<224:
  left=max((224-w)//2,0);top=max((224-h)//2,0)
  im=ImageOps.expand(im,(left,top,max((224-w+1)//2,0),max((224-h+1)//2,0)),fill=0);w,h=im.size
 left=int(round((w-224)/2.0));top=int(round((h-224)/2.0))
 im=im.crop((left,top,left+224,top+224))
 return (torch.from_numpy(np.array(im,copy=True)).permute(2,0,1).float()/255-mean)/std
rows=json.loads(Path(args.manifest).read_text())['results'];assert len({r['sha256'] for r in rows})==len(rows)
if args.robustness:
 rng=random.Random(20261130);rows=sum([rng.sample([r for r in rows if r['expected_fake']==c],50) for c in [False,True]],[])
variants=['jpeg_quality40','resize128','screenshot'] if args.robustness else ['original']
report={'model':'UniversalFakeDetect CLIP ViT-L/14','provenance':provenance,'manifest':args.manifest,'preprocessing':'CenterCrop224; CLIP normalization; no resize; unnormalized projected features + linear head + sigmoid','load_seconds':time.perf_counter()-start,'results':[]}
for variant in variants:
 for pos in range(0,len(rows),4):
  batch=rows[pos:pos+4];tensors=[]
  for r in batch:
   im=Image.open(r['path']).convert('RGB')
   if variant=='jpeg_quality40':
    buf=io.BytesIO();im.save(buf,format='JPEG',quality=40);buf.seek(0);im=Image.open(buf).convert('RGB')
   elif variant=='resize128':im.thumbnail((128,128),Image.Resampling.LANCZOS)
   elif variant=='screenshot':
    im.thumbnail((480,480),Image.Resampling.LANCZOS);canvas=Image.new('RGB',(640,640),'white');canvas.paste(im,((640-im.width)//2,(640-im.height)//2));im=canvas
   tensors.append(preprocess(im))
  start=time.perf_counter()
  with torch.inference_mode():scores=head(visual(torch.stack(tensors))).sigmoid().flatten().tolist()
  sec=(time.perf_counter()-start)/len(batch)
  for r,score in zip(batch,scores):report['results'].append({**r,'transformation':variant,'fake_score':score,'batch_seconds_per_image':sec})
  report['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
  Path(args.output).write_text(json.dumps(report,indent=2))
  if pos%80==0:print(variant,len(report['results']),flush=True)
print('Completed',len(report['results']),flush=True)
