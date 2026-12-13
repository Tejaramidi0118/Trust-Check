"""Paired speech robustness diagnostic; not independent modern-clone validation."""
import hashlib,json,os,random
from pathlib import Path
import numpy as np
import soundfile as sf
import torch
from scipy.signal import resample_poly
from transformers import AutoFeatureExtractor,AutoModelForAudioClassification
B=Path(__file__).resolve().parent;E=B.parent/'readiness'
os.environ['HF_HUB_OFFLINE']='1';torch.set_num_threads(4)
name='HyperMoon/wav2vec2-base-960h-finetuned-deepfake';rev='c73de548282dd35b6dec0844b924e3a931f3abfc'
processor=AutoFeatureExtractor.from_pretrained(name,revision=rev,cache_dir=E/'model-cache',local_files_only=True)
model=AutoModelForAudioClassification.from_pretrained(name,revision=rev,cache_dir=E/'model-cache',local_files_only=True,weights_only=True).eval();assert model.config.id2label[1]=='spoof'
rows=json.loads((E/'audio2019-manifest.json').read_text())['results'];rng=random.Random(20261201)
rows=sum([rng.sample([r for r in rows if r['expected_fake']==c],20) for c in [False,True]],[])
report={'model':name,'revision':rev,'scope':'40 existing speech samples, 4 paired views each. No independent-domain or full application accuracy claim. First 10 seconds only.','results':[]}
noise_rng=np.random.default_rng(20261201)
for i,row in enumerate(rows):
 assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
 wave,sr=sf.read(row['path']);wave=wave.mean(axis=1) if wave.ndim>1 else wave
 if sr!=16000:wave=resample_poly(wave,16000,sr)
 wave=wave[:160000].astype(np.float32)
 noise=noise_rng.normal(size=len(wave));rms=np.sqrt(np.mean(wave**2));noise=noise/(np.sqrt(np.mean(noise**2))+1e-12)*rms/10
 variants={'original':wave,'telephone8k':resample_poly(resample_poly(wave,1,2),2,1).astype(np.float32),'noise20dB':(wave+noise).astype(np.float32),'gain_quarter':wave*.25}
 for variant,signal in variants.items():
  with torch.inference_mode():score=model(**processor(signal,sampling_rate=16000,return_tensors='pt')).logits.softmax(-1)[0,1].item()
  report['results'].append({'sha256':row['sha256'],'expected_fake':row['expected_fake'],'variant':variant,'fake_score':score,'attack':row['attack'],'speaker_id':row['speaker_id']})
 (B/'audio-robustness.json').write_text(json.dumps(report,indent=2))
 if (i+1)%10==0:print('Audio robust',i+1,'/40',flush=True)
summary={}
for variant in variants:
 rows2=[r for r in report['results'] if r['variant']==variant];tp=sum(r['fake_score']>=.5 and r['expected_fake'] for r in rows2);fp=sum(r['fake_score']>=.5 and not r['expected_fake'] for r in rows2)
 summary[variant]={'tp':tp,'fp':fp,'tn':20-fp,'fn':20-tp,'recall':tp/20,'false_positive_rate':fp/20}
report['metrics']=summary;(B/'audio-robustness.json').write_text(json.dumps(report,indent=2));print(json.dumps(summary),flush=True)
