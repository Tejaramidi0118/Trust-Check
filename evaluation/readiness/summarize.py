"""Report per-class outcomes without hiding abstentions or class imbalance."""
import json,math
from pathlib import Path
BASE=Path(__file__).resolve().parent

def wilson(k,n):
 if not n:return None
 z=1.96;p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
 return [round(c-h,4),round(c+h,4)]
def metrics(rows):
 n=len(rows);tp=sum(r['expected_fake'] and r['fake_score']>=.5 for r in rows);fn=sum(r['expected_fake'] and r['fake_score']<.5 for r in rows);fp=sum(not r['expected_fake'] and r['fake_score']>=.5 for r in rows);tn=n-tp-fn-fp
 return {'n':n,'tp':tp,'tn':tn,'fp':fp,'fn':fn,'accuracy':(tp+tn)/n if n else None,'fake_recall':tp/(tp+fn) if tp+fn else None,'real_false_positive_rate':fp/(fp+tn) if fp+tn else None,'real_fpr_wilson95':wilson(fp,fp+tn),'fake_recall_wilson95':wilson(tp,tp+fn),'high_score_fake_calls':sum(r['fake_score']>=.85 for r in rows),'real_called_fake_at85':sum(not r['expected_fake'] and r['fake_score']>=.85 for r in rows),'ambiguous_score_15_to85':sum(.15<r['fake_score']<.85 for r in rows)}
if __name__=='__main__':
 out={}
 for path in BASE.glob('*baseline.json'):
  if path.name.startswith('._'):continue
  data=json.loads(path.read_text())
  if data.get('results') and 'fake_score' in data['results'][0]:
   out[path.stem]=metrics(data['results'])
   if any('generator' in r for r in data['results']):out[path.stem]['per_generator']={g:metrics([r for r in data['results'] if r.get('generator')==g]) for g in sorted({r['generator'] for r in data['results']})}
 (BASE/'metrics.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
