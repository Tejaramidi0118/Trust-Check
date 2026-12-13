"""Summarize complete runs; never select on the reserved holdout."""
import json,sys,statistics
from pathlib import Path
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'readiness'))
from summarize import metrics
out={}
for name in ['ateeqq','organika']:
 p=BASE/(name+'-regression.json')
 if not p.exists():continue
 d=json.loads(p.read_text());rows=d['results']
 if len(rows)!=800:continue
 m=metrics(rows);m['passes_prespecified_gate']=m['real_false_positive_rate']<=.05 and m['fake_recall']>=.7
 m['median_batch_seconds_per_image']=statistics.median(r['batch_seconds_per_image'] for r in rows)
 m['peak_rss_bytes']=d['peak_rss_bytes'];m['parameters']=d['parameters']
 m['per_generator']={g:metrics([r for r in rows if r['generator']==g]) for g in sorted({r['generator'] for r in rows})}
 out[name]=m
(BASE/'comparison-metrics.json').write_text(json.dumps(out,indent=2))
for name,m in out.items():print(name,{k:v for k,v in m.items() if k!='per_generator'})
