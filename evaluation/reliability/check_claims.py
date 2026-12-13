import sys,json,time,hashlib
from pathlib import Path
from unittest.mock import patch
B=Path(__file__).resolve().parent;R=B.parents[1]
sys.path.insert(0,str(R/'evaluation/readiness'))
import run_claims as base
import requests
original=requests.post;last=0

def paced(url,*args,**kwargs):
 global last
 if 'api.groq.com' in url:
  time.sleep(max(0,12-(time.monotonic()-last)));last=time.monotonic()
 return original(url,*args,**kwargs)
report={'scope':'Four existing regression claims, not independent accuracy. Minimum 12 seconds between Groq calls.','code_sha256':hashlib.sha256((R/'backend/evidence_verifier.py').read_bytes()).hexdigest(),'results':[]}
with patch('evidence_verifier.requests.post',side_effect=paced):
 for case in [base.CASES[i] for i in [2,3,6,7]]:
  row=base.run(case);report['results'].append(row);(B/'claim-regression.json').write_text(json.dumps(report,indent=2));print(row['id'],row.get('result',{}).get('verdict',row.get('error')),row.get('result',{}).get('evidence_counts'),flush=True)
