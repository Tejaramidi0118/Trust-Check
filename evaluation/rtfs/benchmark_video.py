"""Pinned video model on 40 paired clips; two predeclared sampling diagnostics."""
import os,json,hashlib,time,resource,sys,statistics,platform
from importlib.metadata import version
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1';os.environ['HF_HUB_DISABLE_PROGRESS_BARS']='1'
import torch,av
from transformers import VideoMAEForVideoClassification,VideoMAEImageProcessor,VideoClassificationPipeline
B=Path(__file__).resolve().parent;sys.path.insert(0,str(B.parents[1]/'backend'))
from video_signals import temporal_signal
p=json.loads((B/'model-provenance.json').read_text());output=B/'video-results.json'
if output.exists():raise SystemExit('Existing result report; refusing to overwrite.')
torch.set_num_threads(4)
device="mps" if torch.backends.mps.is_available() else "cpu"
print("Inference device:",device,flush=True)
config=str(Path(p['files']['config.json']).parent)
# Individual blob files may not share a directory, so use the pinned snapshot cache.
cache=B.parent/'readiness/model-cache'
model=VideoMAEForVideoClassification.from_pretrained(p['model'],revision=p['revision'],cache_dir=cache,local_files_only=True,weights_only=True).eval()
processor=VideoMAEImageProcessor.from_pretrained(p['model'],revision=p['revision'],cache_dir=cache,local_files_only=True)
pipe=VideoClassificationPipeline(model=model,image_processor=processor,device=device)
assert model.config.id2label=={0:'deepfake',1:'real'}
rows=json.loads((B/'manifest.json').read_text())['results'];assert len(rows)==40
report={'device':device,'python':platform.python_version(),'environment':{n:version(n) for n in ['torch','transformers','av','Pillow']},'model':p['model'],'revision':p['revision'],'checkpoint_sha256':p['sha256'],'num_frames':model.config.num_frames,'threshold':.5,'scope':'40 size-filtered RTFS clips, 20 paired original IDs; not independent population accuracy or audio validation.','results':[]}
for mode in ['default_first_frames','whole_span_stride']:
 for i,row in enumerate(rows,1):
  result={k:row[k] for k in ['file','sha256','pair','expected_visual_fake']};result.update(mode=mode,generator=row.get('generator','original'))
  assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
  start=time.perf_counter()
  try:
   with av.open(row['path']) as container:
    stream=container.streams.video[0];total=stream.frames
    if not total:total=sum(1 for _ in container.decode(video=0))
    fps=float(stream.average_rate) if stream.average_rate else None
   rate=1 if mode=='default_first_frames' else max(1,total//model.config.num_frames)
   with torch.inference_mode():predictions=pipe(row['path'],frame_sampling_rate=rate)
   score=temporal_signal(predictions)
   if score is None:raise ValueError('Unknown or invalid output labels')
   result.update(fake_score=score,predictions=predictions,total_frames=total,fps=fps,frame_sampling_rate=rate,status='ok')
  except Exception as exc:result.update(status='unavailable',error_type=type(exc).__name__,error_message=str(exc)[:400])
  result['seconds']=round(time.perf_counter()-start,3);report['results'].append(result);report['peak_rss_bytes']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
  if device=='mps':report['mps_driver_allocated_bytes']=torch.mps.driver_allocated_memory()
  output.write_text(json.dumps(report,indent=2))
  if len(report['results'])>=3 and all(x['status']=='unavailable' for x in report['results'][-3:]):
   raise RuntimeError('Three consecutive inference failures; report preserved for diagnosis.')
  if i%5==0:print(mode,i,'/40',flush=True)
metrics={}
for mode in ['default_first_frames','whole_span_stride']:
 subset=[r for r in report['results'] if r['mode']==mode];valid=[r for r in subset if r['status']=='ok'];tp=sum(r['expected_visual_fake'] and r['fake_score']>=.5 for r in valid);fp=sum(not r['expected_visual_fake'] and r['fake_score']>=.5 for r in valid)
 metrics[mode]={'tp':tp,'fp':fp,'real_tested':sum(not r['expected_visual_fake'] for r in valid),'fake_tested':sum(r['expected_visual_fake'] for r in valid),'unavailable':40-len(valid),'median_seconds':statistics.median(r['seconds'] for r in subset),'passes':len(valid)==40 and tp>=14 and fp<=1}
report['metrics']=metrics;report['complete']=True;output.write_text(json.dumps(report,indent=2));print(json.dumps(metrics),flush=True)
