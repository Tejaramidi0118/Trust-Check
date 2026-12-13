"""Same production verifier, sequential and paced to separate quota pressure from accuracy."""
import hashlib,json,time
from datetime import datetime,timezone
from unittest.mock import patch
import run_claims as base
import requests
real_post=requests.post
last=0.0
headers_seen=[]
def paced_post(url,*args,**kwargs):
 global last
 if 'api.groq.com' in url:
  time.sleep(max(0,12-(time.monotonic()-last)))
  last=time.monotonic()
 r=real_post(url,*args,**kwargs)
 if 'api.groq.com' in url:
  headers_seen.append({'status':r.status_code,**{k:v for k,v in r.headers.items() if k.lower().startswith('x-ratelimit') or k.lower()=='retry-after'}})
 return r
out=base.ROOT/'evaluation/readiness/claim-paced.json'
report={'started_at':datetime.now(timezone.utc).isoformat(),'code_sha256':hashlib.sha256((base.ROOT/'backend/evidence_verifier.py').read_bytes()).hexdigest(),'notes':'Same verifier; sequential, minimum 12 seconds between Groq calls. Latency includes benchmark pacing. No retries or prompt changes.','results':[]}
with patch('evidence_verifier.requests.post',side_effect=paced_post):
 for case in base.CASES:
  row=base.run(case);report['results'].append(row);report['rate_limit_headers']=headers_seen
  out.write_text(json.dumps(report,indent=2))
  print(row['id'],row.get('result',{}).get('verdict',row.get('error')),row['seconds'],flush=True)
