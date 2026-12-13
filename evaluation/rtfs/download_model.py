import os,json,hashlib
from pathlib import Path
os.environ['HF_HUB_DISABLE_XET']='1'
os.environ['HF_HUB_DISABLE_PROGRESS_BARS']='1'
from huggingface_hub import hf_hub_download,HfApi
B=Path(__file__).resolve().parent;cache=B.parent/'readiness/model-cache'
name='shylhy/videomae-large-finetuned-deepfake-subset';rev='2cbeca77c171af587f215a7d262ab6c47cbcea17'
info=HfApi().model_info(name,revision=rev,files_metadata=True)
expected=next(x.lfs.sha256 for x in info.siblings if x.rfilename=='model.safetensors')
files={}
for filename in ['config.json','preprocessor_config.json','README.md','model.safetensors']:
 path=hf_hub_download(name,filename,revision=rev,cache_dir=cache)
 files[filename]=str(Path(path).resolve());print('Cached',filename,flush=True)
h=hashlib.sha256()
with open(files['model.safetensors'],'rb') as f:
 for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
assert h.hexdigest()==expected
(B/'model-provenance.json').write_text(json.dumps({'model':name,'revision':rev,'sha256':expected,'files':files,'license':'CC-BY-NC-4.0 per model card'},indent=2))
print('Checkpoint hash verified',flush=True)
