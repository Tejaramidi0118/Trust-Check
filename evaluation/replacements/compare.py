"""Compare fixed pretrained checkpoints. No training or threshold tuning."""
import argparse,json,os,time,resource
from pathlib import Path
os.environ['HF_HUB_DISABLE_XET']='1'
from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parents[2]/'.env')
import torch
from PIL import Image
from transformers import AutoImageProcessor,AutoModelForImageClassification
BASE=Path(__file__).resolve().parent;DATA=BASE.parent/'readiness'
MODELS={'ateeqq':('Ateeqq/ai-vs-human-image-detector','60e82406916921b823616bee33397baab38af3f0'), 'organika':('Organika/sdxl-detector','b37fede8562cb72b89ec201c0987f96ba21b518a')}
p=argparse.ArgumentParser();p.add_argument('candidate',choices=MODELS);p.add_argument('--manifest',default=str(DATA/'genimage-manifest.json'));p.add_argument('--output');a=p.parse_args()
torch.set_num_threads(4);name,rev=MODELS[a.candidate]
start=time.perf_counter()
processor=AutoImageProcessor.from_pretrained(name,revision=rev,cache_dir=DATA/'model-cache',trust_remote_code=False)
model=AutoModelForImageClassification.from_pretrained(name,revision=rev,cache_dir=DATA/'model-cache',trust_remote_code=False,use_safetensors=True).eval()
labels=model.config.id2label;print('Labels',labels,flush=True)
fake=[i for i,label in labels.items() if label.lower() in ['ai','artificial','fake','ai-generated']]
assert len(fake)==1,labels
manifest=json.loads(Path(a.manifest).read_text());rows=manifest['results'];assert len(set(r['sha256'] for r in rows))==len(rows)
report={'model':name,'revision':rev,'labels':labels,'manifest':a.manifest,'load_seconds':time.perf_counter()-start,'parameters':sum(p.numel() for p in model.parameters()),'results':[]}
out=Path(a.output) if a.output else BASE/(a.candidate+'-regression.json')
for pos in range(0,len(rows),8):
 batch=rows[pos:pos+8];images=[Image.open(r['path']).convert('RGB') for r in batch];start=time.perf_counter()
 with torch.inference_mode(): scores=model(**processor(images=images,return_tensors='pt')).logits.softmax(-1)[:,fake[0]].tolist()
 sec=(time.perf_counter()-start)/len(batch)
 for r,s in zip(batch,scores):report['results'].append({**r,'fake_score':s,'batch_seconds_per_image':sec})
 report['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 out.write_text(json.dumps(report,indent=2))
 if pos%80==0:print(a.candidate,len(report['results']),'/',len(rows),flush=True)
print('DONE',out.name,flush=True)
