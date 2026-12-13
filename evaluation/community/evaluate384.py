"""Run regression, advance only when the predeclared gate passes."""
import json,subprocess,sys,statistics
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'readiness'))
from summarize import metrics

def run(manifest,output,robust=False):
 args=[sys.executable,str(BASE/'benchmark.py'),'--variant','384','--manifest',str(manifest),'--output',str(output)]
 if robust:args.append('--robustness')
 subprocess.run(args,check=True)
 return json.loads(output.read_text())
def describe(d):
 m=metrics(d['results']);m['passes_gate']=m['real_false_positive_rate']<=.05 and m['fake_recall']>=.7
 m['median_batch_seconds_per_image']=statistics.median(r['batch_seconds_per_image'] for r in d['results']);m['peak_rss_bytes']=d['peak_rss_bytes']
 m['per_generator']={g:metrics([r for r in d['results'] if r['generator']==g]) for g in sorted({r['generator'] for r in d['results']})}
 return m
out={};reg=run(BASE.parent/'readiness/genimage-manifest.json',BASE/'regression384.json');assert len(reg['results'])==800
out['regression']=describe(reg)
print('REGRESSION',{k:v for k,v in out['regression'].items() if k!='per_generator'},flush=True)
if out['regression']['passes_gate']:
 hold=run(BASE.parent/'replacements/heldout-manifest.json',BASE/'heldout384.json');assert len(hold['results'])==400
 out['heldout']=describe(hold)
 if out['heldout']['passes_gate']:
  robust=run(BASE.parent/'replacements/heldout-manifest.json',BASE/'robustness384.json',True)
  out['robustness']={t:metrics([r for r in robust['results'] if r['transformation']==t]) for t in sorted({r['transformation'] for r in robust['results']})}
else:out['heldout_status']='Untouched: regression gate failed'
(BASE/'metrics384.json').write_text(json.dumps(out,indent=2))
print('Evaluation complete. No production changes.',flush=True)
