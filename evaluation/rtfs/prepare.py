"""Small pinned, paired video benchmark with hard download limits."""
import csv,io,json,random,hashlib,subprocess
from pathlib import Path
import requests
B=Path(__file__).resolve().parent;E=B.parent
DATA=E/'readiness/data/rtfs';DATA.mkdir(exist_ok=True)
REPO='kontur-ai/rtfs-10k';REV='83063ae33220e8da968587d4365bd986c7005835'
BASE=f'https://huggingface.co/datasets/{REPO}/resolve/{REV}/'
s=requests.Session();tables={}
for name in ['videos.csv','inswapper.csv','uniface.csv']:
 r=s.get(BASE+name,timeout=30);r.raise_for_status();(DATA/name).write_bytes(r.content)
 tables[name]=list(csv.DictReader(io.StringIO(r.text)))
print('Columns:',{k:list(v[0]) for k,v in tables.items()},flush=True)
(B/'metadata-summary.json').write_text(json.dumps({'repo':REPO,'revision':REV,'columns':{k:list(v[0]) for k,v in tables.items()},'rows':{k:len(v) for k,v in tables.items()}},indent=2))
# Size-filtered, seeded convenience sample; not representative population accuracy.
from concurrent.futures import ThreadPoolExecutor
import threading
videos={r['filename']:r for r in tables['videos.csv'] if float(r['size'])<=2048}
rng=random.Random(20261129);chosen=[];seen=set()
for generator in ['inswapper','uniface']:
 candidates=[r for r in tables[generator+'.csv'] if r['video'] in videos and r['success']=='True']
 rng.shuffle(candidates);count=0
 for row in candidates:
  original=videos[row['video']]
  if original['id'] in seen:continue
  seen.add(original['id']);count+=1
  chosen += [{'file':'original_videos/'+row['video'],'expected_visual_fake':False,'pair':original['id'],'original_link':original['original_link']},
             {'file':generator+'/'+row['filename'],'expected_visual_fake':True,'generator':generator,'pair':original['id'],'original_link':original['original_link']}]
  if count==10:break
 assert count==10
selection=B/'selection.json'
if selection.exists():assert json.loads(selection.read_text())==chosen
else:selection.write_text(json.dumps(chosen,indent=2))
limit=150*1024**2;transferred=sum(p.stat().st_size for p in DATA.glob('*.csv'));lock=threading.Lock()
def fetch(row):
 global transferred
 rel=Path(row['file']);assert len(rel.parts)==2 and rel.suffix=='.mp4' and '..' not in rel.parts
 target=DATA/rel;target.parent.mkdir(exist_ok=True)
 if not target.exists():
  part=target.with_suffix('.partial')
  try:
   with requests.get(BASE+row['file'],stream=True,timeout=30) as response:
    response.raise_for_status();size=0
    with part.open('wb') as f:
     for chunk in response.iter_content(65536):
      with lock:
       transferred+=len(chunk)
       if transferred>limit:raise RuntimeError('150 MiB transfer cap reached')
      size+=len(chunk)
      if size>10*1024**2:raise RuntimeError('Individual file exceeds 10 MiB cap')
      f.write(chunk)
   part.replace(target)
  except Exception:
   part.unlink(missing_ok=True);raise
 raw=target.read_bytes()
 probe=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_type,width,height','-of','json',str(target)],capture_output=True,text=True,check=True,timeout=20)
 info=json.loads(probe.stdout);assert any(x.get('codec_type')=='video' for x in info['streams'])
 # Actually decode the first frame, not just inspect a filename/container.
 subprocess.run(['ffmpeg','-v','error','-i',str(target),'-frames:v','1','-f','null','-'],capture_output=True,check=True,timeout=30)
 return {**row,'path':str(target),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'media':info}
report={'dataset':REPO,'revision':REV,'license':'CC-BY-SA-4.0 per dataset card','sampling':'20 unique original YouTube IDs, one paired fake each; 10 inswapper and 10 uniface. Originals <=2 MiB. Seed 20261129. No audio authenticity labels.','results':[]}
with ThreadPoolExecutor(max_workers=4) as pool:
 for row in pool.map(fetch,chosen):
  report['results'].append(row);(B/'manifest.json').write_text(json.dumps(report,indent=2))
  if len(report['results'])%10==0:print('Downloaded and decoded',len(report['results']),'/40',flush=True)
report['total_media_bytes']=sum(x['bytes'] for x in report['results']);report['complete']=True
(B/'manifest.json').write_text(json.dumps(report,indent=2));print('Complete. Media MiB:',round(report['total_media_bytes']/1024**2,2),flush=True)
