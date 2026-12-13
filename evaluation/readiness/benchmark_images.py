"""Fixed balanced sample from CIFAKE's published test split; no threshold tuning."""
import hashlib, io, json, os, random, time
from datetime import datetime, timezone
from pathlib import Path
import pyarrow.parquet as pq
import torch
from PIL import Image
from transformers import AutoImageProcessor, AutoModelForImageClassification
BASE=Path(__file__).resolve().parent
MODEL='prithivMLmods/Deep-Fake-Detector-v2-Model'
REV='3a99ae26f52c7ac7c3a53103b6cf3a8b617f7093'
os.environ['HF_HUB_DISABLE_XET']='1'
torch.set_num_threads(4)
table=pq.read_table(BASE/'data/cifake-test.parquet').to_pylist()
rng=random.Random(20261129)
selected=[]
for label in [0,1]:
 indices=[i for i,r in enumerate(table) if r['label']==label]
 selected+=rng.sample(indices,500)
rng.shuffle(selected)
processor=AutoImageProcessor.from_pretrained(MODEL,revision=REV,cache_dir=BASE/'model-cache')
model=AutoModelForImageClassification.from_pretrained(MODEL,revision=REV,cache_dir=BASE/'model-cache',use_safetensors=True).eval()
print('Model label mapping:',model.config.id2label,flush=True)
fake_indices=[int(i) for i,n in model.config.id2label.items() if 'fake' in n.lower()]
if len(fake_indices)!=1:raise RuntimeError('Unknown model label mapping; refusing guessed labels')
report={'dataset':'dragonintelligence/CIFAKE-image-dataset','dataset_revision':'6eebd6090fe3c0d9d44f899a25f0a34e3c2dad31','split':'test','seed':20261129,'model':MODEL,'model_revision':REV,'label_mapping':model.config.id2label,'started_at':datetime.now(timezone.utc).isoformat(),'limitations':'CIFAKE images are 32x32, mostly objects. This is cross-domain stress testing, not face-swap or modern-video accuracy. Upstream detector training overlap is not ruled out.','results':[]}
seen=set()
for pos in range(0,len(selected),8):
 ids=selected[pos:pos+8]; images=[];metas=[]
 for idx in ids:
  row=table[idx];raw=row['image']['bytes'];digest=hashlib.sha256(raw).hexdigest()
  if digest in seen:raise RuntimeError('Duplicate sample; revise sample manifest before inference')
  seen.add(digest);im=Image.open(io.BytesIO(raw)).convert('RGB');images.append(im)
  metas.append({'row_index':idx,'sha256':digest,'expected_fake':row['label']==0,'width':im.width,'height':im.height})
 start=time.perf_counter()
 with torch.inference_mode():scores=model(**processor(images=images,return_tensors='pt')).logits.softmax(-1)[:,fake_indices[0]].tolist()
 elapsed=time.perf_counter()-start
 for meta,score in zip(metas,scores):report['results'].append({**meta,'fake_score':score,'seconds_per_image_batch':elapsed/len(images)})
 (BASE/'image-cifake-baseline.json').write_text(json.dumps(report,indent=2))
 if pos%80==0:print('Processed',len(report['results']),'of',len(selected),flush=True)
print('DONE',len(report['results']),flush=True)
