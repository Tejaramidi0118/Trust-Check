"""Frozen cross-generator evaluation, followed by paired robustness checks."""
import io,json,os,random,time
from pathlib import Path
import torch
from PIL import Image
from transformers import AutoImageProcessor,AutoModelForImageClassification
BASE=Path(__file__).resolve().parent;MODEL='prithivMLmods/Deep-Fake-Detector-v2-Model';REV='3a99ae26f52c7ac7c3a53103b6cf3a8b617f7093'
os.environ['HF_HUB_DISABLE_XET']='1';torch.set_num_threads(4)
manifest=json.loads((BASE/'genimage-manifest.json').read_text())
assert len(manifest['results'])==800,'Incomplete dataset download'
assert len({r['sha256'] for r in manifest['results']})==800,'Duplicate files in sample'
processor=AutoImageProcessor.from_pretrained(MODEL,revision=REV,cache_dir=BASE/'model-cache',local_files_only=True)
model=AutoModelForImageClassification.from_pretrained(MODEL,revision=REV,cache_dir=BASE/'model-cache',local_files_only=True,use_safetensors=True).eval()
assert model.config.id2label[1]=='Deepfake'
report={'dataset':manifest['dataset'],'dataset_revision':manifest['revision'],'model':MODEL,'model_revision':REV,'scope':'800 unique viewer-delivered test images, fixed 50 per generator and 400 real. Viewer encoding may differ from original bytes; compare recorded MD5 and dimensions.','results':[]}
for pos in range(0,800,8):
 rows=manifest['results'][pos:pos+8];images=[Image.open(r['path']).convert('RGB') for r in rows];start=time.perf_counter()
 with torch.inference_mode():scores=model(**processor(images=images,return_tensors='pt')).logits.softmax(-1)[:,1].tolist()
 for r,im,score in zip(rows,images,scores):report['results'].append({**r,'decoded_width':im.width,'decoded_height':im.height,'fake_score':score,'seconds_per_image_batch':(time.perf_counter()-start)/len(images)})
 (BASE/'image-genimage-baseline.json').write_text(json.dumps(report,indent=2))
 if pos%80==0:print('GenImage',len(report['results']),'/800',flush=True)
rng=random.Random(20261129);rows=[]
for expected in [True,False]:rows+=rng.sample([r for r in manifest['results'] if r['expected_fake']==expected],50)
robust={'scope':'Paired transformations of 100 baseline examples, not 200 additional independent samples. No thresholds tuned.','results':[]}
for kind in ['jpeg_quality40','resize128']:
 for pos in range(0,len(rows),8):
  batch=rows[pos:pos+8];images=[]
  for r in batch:
   im=Image.open(r['path']).convert('RGB')
   if kind=='jpeg_quality40':
    buf=io.BytesIO();im.save(buf,format='JPEG',quality=40);buf.seek(0);im=Image.open(buf).convert('RGB')
   else:im.thumbnail((128,128),Image.Resampling.LANCZOS)
   images.append(im)
  with torch.inference_mode():scores=model(**processor(images=images,return_tensors='pt')).logits.softmax(-1)[:,1].tolist()
  for r,s in zip(batch,scores):robust['results'].append({'row_index':r['row_index'],'expected_fake':r['expected_fake'],'generator':r['generator'],'transformation':kind,'fake_score':s})
  (BASE/'image-robustness.json').write_text(json.dumps(robust,indent=2))
 print('Completed robustness',kind,flush=True)
