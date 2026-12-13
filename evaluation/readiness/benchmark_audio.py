"""Existing speech detector on a public ASVspoof2015 subset; no thresholds tuned."""
import hashlib,io,json,os,time
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
import soundfile as sf
import torch
from scipy.signal import resample_poly
from transformers import AutoFeatureExtractor, AutoModelForAudioClassification
BASE=Path(__file__).resolve().parent
MODEL='HyperMoon/wav2vec2-base-960h-finetuned-deepfake';REV='c73de548282dd35b6dec0844b924e3a931f3abfc'
os.environ['HF_HUB_DISABLE_XET']='1';torch.set_num_threads(4)
processor=AutoFeatureExtractor.from_pretrained(MODEL,revision=REV,cache_dir=BASE/'model-cache')
model=AutoModelForAudioClassification.from_pretrained(MODEL,revision=REV,cache_dir=BASE/'model-cache',weights_only=True).eval()
assert model.config.id2label[1]=='spoof'
report={'dataset':'DynamicSuperb/SpoofDetection_ASVspoof2015','dataset_revision':'384baf658922f218287af4ca3933353412057e8a','model':MODEL,'model_revision':REV,'scope':'Speech detector only, not legacy scene/music dispatch or end-to-end video. 189 spoof / 11 authentic: not a balanced accuracy study; report per-class rates. ASV2015 is an older domain.','results':[]}
for i,row in enumerate(pq.read_table(BASE/'data/asvspoof2015-test.parquet').to_pylist(),1):
 raw=row['audio']['bytes'];wave,sr=sf.read(io.BytesIO(raw));wave=wave.mean(axis=1) if wave.ndim>1 else wave
 if sr!=16000:wave=resample_poly(wave,16000,sr)
 duration=len(wave)/16000
 # Bound inference to 10 seconds and record the truncation explicitly.
 wave=wave[:160000].astype(np.float32)
 start=time.perf_counter()
 with torch.inference_mode():score=model(**processor(wave,sampling_rate=16000,return_tensors='pt')).logits.softmax(-1)[0,1].item()
 report['results'].append({'file':row['file'],'sha256':hashlib.sha256(raw).hexdigest(),'expected_fake':row['label']=='spoofed','fake_score':score,'duration_seconds':duration,'truncated':duration>10,'seconds':time.perf_counter()-start})
 (BASE/'audio-baseline.json').write_text(json.dumps(report,indent=2))
 if i%20==0:print('Audio',i,'/200',flush=True)
