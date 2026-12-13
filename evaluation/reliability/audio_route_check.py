"""Known speech fixtures through actual decoder and Transformers pipeline, offline."""
import json,os,sys
from pathlib import Path
B=Path(__file__).resolve().parent;E=B.parent/'readiness';sys.path.insert(0,str(B.parents[1]/'backend'))
os.environ['HF_HUB_OFFLINE']='1'
import torch
from transformers import AutoFeatureExtractor,AutoModelForAudioClassification,pipeline
from deepfake_detector import DeepfakeDetector
torch.set_num_threads(4)
name='HyperMoon/wav2vec2-base-960h-finetuned-deepfake';rev='c73de548282dd35b6dec0844b924e3a931f3abfc'
extractor=AutoFeatureExtractor.from_pretrained(name,revision=rev,cache_dir=E/'model-cache',local_files_only=True)
model=AutoModelForAudioClassification.from_pretrained(name,revision=rev,cache_dir=E/'model-cache',local_files_only=True,weights_only=True)
d=DeepfakeDetector.__new__(DeepfakeDetector);d.audio_pipe=pipeline('audio-classification',model=model,feature_extractor=extractor,device=-1);d.audio_model_name=name;d.scene_pipe=None;d.music_pipe=None
allrows=json.loads((E/'audio2019-manifest.json').read_text())['results'];rows=sum([[r for r in allrows if r['expected_fake']==label][:4] for label in [False,True]],[])
out={'scope':'Eight existing known-speech fixtures; actual decoding and speech pipeline, scene/music classification bypassed. Integration smoke test, not independent accuracy.','model':name,'revision':rev,'results':[]}
for row in rows:
 result=d.analyze_audio(row['path']);out['results'].append({'sha256':row['sha256'],'expected_fake':row['expected_fake'],'result':result});print(len(out['results']),result.get('verdict','unavailable'),flush=True)
(B/'audio-route-check.json').write_text(json.dumps(out,indent=2))
assert all(r['result'].get('verdict')=='Uncertain' and 'fake_prob' in r['result'] and 'confidence' not in r['result'] for r in out['results'])
print('All eight decoder/pipeline integrations passed',flush=True)
