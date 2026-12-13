import json,hashlib
from pathlib import Path
B=Path(__file__).resolve().parent
def read(n):return json.loads((B/(n+'.json')).read_text())
lock=read('locked')
h=hashlib.sha256((B/'locked.json').read_bytes()).hexdigest()
lines=['# Frontier three-way evaluation','',
       'The lower and upper raw-logit cutoffs are %.6f and %.6f. Boundary ties are inconclusive. These are decision thresholds, not calibrated probabilities.'%(lock['real_below'],lock['ai_above']),'',
       'Cutoffs were selected on 359 previously scored images. Each cutoff allows at most 4%% opposite-class decisions within each calibration source, view and class. The middle region abstains. The locked fresh evaluation excluded %d possible duplicates before scoring.'%len(read('audit')['excluded']),'',
       'Each triplet gives counts in the order **Likely real / Inconclusive / Likely AI**. AI recall and real correct rate use every example of that class. Specificity includes abstentions. The default column shows AI hits and real false flags at Frontier’s original threshold on exactly these images.','',
       '| Source | View | Real inputs | AI inputs | Real correct | Specificity | AI recall | Default hits / false flags |','|---|---|---|---|---|---|---|---|']
groups={}
seen=set()
for group in ['forenroute','ai2k','web','folder']:
    doc=read(group+'-scores')
    assert doc['config']==h
    rows=doc['results']
    for x in rows:
        assert x['sha256'] not in seen
        seen.add(x['sha256'])
        assert len(x['labels'])==4
        for s,p in zip(x['logits'],x['labels']):
            assert p==('Likely real' if s<lock['real_below'] else 'Likely AI' if s>lock['ai_above'] else 'Inconclusive')
    groups[group]=rows
assert len(seen)==424-len(read('audit')['excluded'])
for group in ['forenroute','ai2k','combined','web']:
    rows=groups[group] if group!='combined' else groups['forenroute']+groups['ai2k']
    for i,view in enumerate(['Original','JPEG 40','Resize 256','Resize + JPEG 65']):
        a,b=[[r for r in rows if r['fake']==c] for c in (0,1)]
        real,ai=[[sum(r['labels'][i]==k for r in g) for k in ('Likely real','Inconclusive','Likely AI')] for g in (a,b)]
        assert sum(real)==len(a) and sum(ai)==len(b)
        default=[sum(x['default_ai'][i] for x in g) for g in [b,a]]
        trip=lambda l:' / '.join(map(str,l))
        lines.append(f'| {group} | {view} | {trip(real)} | {trip(ai)} | {real[0]/len(a):.1%} | {1-real[2]/len(a):.1%} | {ai[2]/len(b):.1%} | {trip(default)} |')
lines+=['','## Project examples','','Filename labels only. Excluded from calibration and benchmark totals.','','| File | Original | JPEG 40 | Resize 256 | Resize + JPEG 65 |','|---|---|---|---|---|']
for r in groups['folder']:lines.append('| '+r['key']+' | '+' | '.join(r['labels'])+' |')
lines+=['','## Scope','','Combined includes only ForenRoute and AI2K. These are new samples from previously used distributions. The separate LuckyCow stress test uses web search labels inferred from dates and keywords. Agreement with those labels does not establish actual provenance. The views are repeated measurements. File hashes and a 256-bit difference hash with maximum distance 12 check overlap against the local comparison history. Upstream model training overlap is unknown. This evaluates synthesis signals only. A low score cannot certify an image as unedited.']
(B/'RESULTS.md').write_text('\n'.join(lines)+'\n')
print('\n'.join(x for x in lines if 'Original |' in x or 'combined' in x or '.jp' in x))
