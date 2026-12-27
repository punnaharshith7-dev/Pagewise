"""Regenerate both tabular exports from raw inputs or change the four assumptions."""
import csv
from pathlib import Path
base=Path(__file__).resolve().parent
weights=(.30,.35,.20,.15) # TLR, RPC, GO, OI respectively
assert abs(sum(weights)-1)<1e-8

def read(path):
    with (base/path).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def write(path,rows):
    with (base/path).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def rank(weights):
    scores=[]
    for row in read('universities.csv'):
        score=sum(float(row[k])*w for k,w in zip(('TLR','RPC','GO','OI'),weights))
        scores.append(dict(Fit=f'{score:.2f}',**row))
    return [dict(Priority=i,**r) for i,r in enumerate(sorted(scores,key=lambda r:-float(r['Fit'])),1)]

if __name__=='__main__':
    write('runs/Universities.csv',rank(weights))
    out=[]
    for a,b in zip(read('runs/dense.csv'),read('runs/hybrid.csv'),strict=True):
        assert a['id']==b['id']
        row={k:a[k] for k in ('id','question','reference','expected_pages')}
        for method, data in [('A',a),('B',b)]:
            row.update({method+'_'+k:data[k] for k in ('score','page','answer','ms','rss_mib','unsupported')})
        out.append(row)
    write('runs/Evaluation.csv',out)
