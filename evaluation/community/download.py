import os,json,hashlib
from pathlib import Path
import requests
from dotenv import load_dotenv
from huggingface_hub import hf_hub_download
BASE=Path(__file__).resolve().parent;load_dotenv(BASE.parents[1]/'.env');os.environ['HF_HUB_DISABLE_XET']='1'
REV='26afc31e6b40c312c3fd42c05a758be62446215b';CODE='ee5b71d43db0f3779e1edd64ee927b13f2dd6ad4'
files={}
for f in ['models.py','dataloader.py','LICENSE']:
 r=requests.get(f'https://raw.githubusercontent.com/JeongsooP/Community-Forensics/{CODE}/{f}',timeout=30);r.raise_for_status();(BASE/(f+'.reference' if f.endswith('.py') else f)).write_bytes(r.content);files[f]=hashlib.sha256(r.content).hexdigest()
p=hf_hub_download('OwensLab/commfor-model-224','model.safetensors',revision=REV,cache_dir=BASE.parent/'readiness/model-cache')
(BASE/'provenance.json').write_text(json.dumps({'model':'OwensLab/commfor-model-224','revision':REV,'code_commit':CODE,'source_hashes':files,'checkpoint':p,'checkpoint_sha256':hashlib.sha256(Path(p).read_bytes()).hexdigest()},indent=2))
print('Checkpoint downloaded and hashed',flush=True)
