import json,math
from pathlib import Path
B=Path(__file__).resolve().parent
r=json.loads((B/'image-adaptation.json').read_text());scores=r['development_scores']
rows=json.loads((B.parent/'replacements/heldout-manifest.json').read_text())['results'];n=len(rows)
def upper(k,n):
 z=1.96;p=k/n;return (p+z*z/(2*n)+z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
selected=None
for hundred in range(50,100):
 t=hundred/100;metrics={}
 for i,name in enumerate(['original','jpeg_quality40','resize128','screenshot']):
  pairs=list(zip(rows,scores[i*n:(i+1)*n]));fp=sum(s>=t and not x['expected_fake'] for x,s in pairs);tp=sum(s>=t and x['expected_fake'] for x,s in pairs)
  metrics[name]={'fp':fp,'tp':tp,'fpr_upper95':upper(fp,200),'fake_recall':tp/200}
 if all(m['fpr_upper95']<=.05 and m['fake_recall']>=.7 for m in metrics.values()):
  selected={'threshold':t,'development':metrics};break
out={'protocol':'CALIBRATION_PLAN.md','selection':selected,'final_status':'not scored'}
path=B/'calibration-selection.json'
if path.exists():assert json.loads(path.read_text())['selection']==selected,'Refuse to change frozen selection'
else:path.write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
