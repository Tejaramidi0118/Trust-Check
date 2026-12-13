import concurrent.futures,hashlib,json,random,time,os
from pathlib import Path
import requests
from dotenv import load_dotenv
BASE=Path(__file__).resolve().parent;REPO='Bisher/ASVspoof_2019_LA';REV='aea92dd83a9c56e070c0b1e9f02e7c0d96216a4c'
load_dotenv(BASE.parents[1]/'.env');headers={'Authorization':'Bearer '+os.environ['HF_TOKEN']}
rng=random.Random(20261129);cache=BASE/'data/audio-row-cache';cache.mkdir(exist_ok=True)
rows=[]
for i in range(20):
 offset=i*3500+rng.randrange(3300);path=cache/f'{offset}.json'
 if path.exists():part=json.loads(path.read_text())
 else:
  time.sleep(2.2)
  r=requests.get('https://datasets-server.huggingface.co/rows',params={'dataset':REPO,'config':'default','split':'test','offset':offset,'length':100},headers=headers,timeout=40);r.raise_for_status();part=r.json()['rows'];path.write_text(json.dumps(part))
 rows+=part
print('Audio pool real',sum(x['row']['key']==0 for x in rows),'spoof',sum(x['row']['key']==1 for x in rows),flush=True)
selected=[]
for label in [0,1]:selected+=rng.sample([x for x in rows if x['row']['key']==label],100)
folder=BASE/'data/asv2019';folder.mkdir(exist_ok=True)
def download(x):
 row=x['row'];audio=row['audio'];audio=audio[0] if isinstance(audio,list) else audio;url=audio['src']
 if REV not in url:raise RuntimeError('Dataset revision changed')
 r=requests.get(url,timeout=40);r.raise_for_status();raw=r.content;p=folder/f"{x['row_idx']}.audio";p.write_bytes(raw)
 return {'row_index':x['row_idx'],'path':str(p),'source_file':row['audio_file_name'],'speaker_id':row['speaker_id'],'attack':row['system_id'],'expected_fake':row['key']==1,'sha256':hashlib.sha256(raw).hexdigest()}
report={'dataset':REPO,'revision':REV,'split':'test','sampling':'20 seeded 100-row windows across eval split; fixed sample of 100 real and 100 spoof. Cluster sample, not full official benchmark.','results':[]}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for i,r in enumerate(pool.map(download,selected),1):
  report['results'].append(r);(BASE/'audio2019-manifest.json').write_text(json.dumps(report,indent=2))
  if i%25==0:print('Downloaded audio',i,'/200',flush=True)
