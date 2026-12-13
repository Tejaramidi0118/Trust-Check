from benchmark import B,read,data
import json,math
names=['current','frontier','dda']
views=['Original','JPEG 40','Resize 256','Resize 256 then JPEG 65']
audit=read(B/'overlap.json')
excluded={i-audit['previous'] for i,j,d in audit['pairs']}
summary={}
agreement={}
def rate(k,n):return f'{k}/{n} ({100*k/n:.1f}%)'
def interval(k,n):
    z=1.96
    ctr=(k+z*z/2)/(n+z*z)
    delta=z*math.sqrt(k*(1-k/n)+z*z/4)/(n+z*z)
    return [round(100*x,2) for x in (ctr-delta,ctr+delta)]
lines=['# TrustCheck image detector comparison','',
       'Each entry shows AI images flagged and real images incorrectly flagged. A score below the threshold is inconclusive. Repeated transformations are paired observations. Passing requires at least 80% recall and strictly less than 5% false flags in every condition on both sources.','']
offset=0
for group in ['forenroute','ai2k','folder']:
    rows=data(group)
    flags={}
    for name in names:
        doc=read(B/f'{name}-{group}.json')
        assert [(x['sha256'],x['fake']) for x in doc['results']]==[(r[2],r[1]) for r in rows]
        flags[name]=[x['flags'] for x in doc['results']]
        assert all(len(v)==4 for v in flags[name])
    flags['majority']=[[sum(flags[n][i][j] for n in names)>=2 for j in range(4)] for i in range(len(rows))]
    lines+=['## '+group,'']
    if group=='folder':
        lines+=['Expected labels are inferred from filenames. These four repeated smoke tests are excluded from benchmark totals.','',
                '| File | Current | Frontier | DDA |','|---|---|---|---|']
        for i,row in enumerate(rows):
            lines.append('| '+row[0]+' | '+' | '.join('Flagged' if flags[n][i][0] else 'Inconclusive' for n in names)+' |')
        break
    lines+=['| Detector | Condition | AI detected | Real falsely flagged | Meets target |','|---|---|---|---|---|']
    summary[group]={}
    agreement[group]={}
    for j,view in enumerate(views):
        agreement[group][view]={}
        for label in (1,0):
            counts=[sum(sum(flags[n][i][j] for n in names)==k for i,row in enumerate(rows) if row[1]==label and i+offset not in excluded) for k in range(4)]
            agreement[group][view]['generated' if label else 'real']=counts
    for name,values in flags.items():
        stats=[]
        for j,view in enumerate(views):
            p,q=[[v[j] for i,v in enumerate(values) if rows[i][1]==label and i+offset not in excluded] for label in [1,0]]
            passed=sum(p)/len(p)>=.8 and sum(q)/len(q)<.05
            stats.append(dict(view=view,generated=len(p),real=len(q),tp=sum(p),fp=sum(q),recall_ci95=interval(sum(p),len(p)),fpr_ci95=interval(sum(q),len(q)),passes=passed))
            lines.append(f'| {name} | {view} | {rate(sum(p),len(p))} | {rate(sum(q),len(q))} | {"Yes" if passed else "No"} |')
        summary[group][name]=stats
    offset+=len(rows)
    lines.append('')
lines+=['','Majority is an exploratory two-of-three vote on the existing decisions. It was not trained or independently validated. See summary.json for Wilson intervals in percent and the separate score files for raw logits.']
(B/'summary.json').write_text(json.dumps(summary,indent=2))
(B/'RESULTS.md').write_text('\n'.join(lines)+'\n')
(B/'agreement.json').write_text(json.dumps(agreement,indent=2))
print('\n'.join(lines))
