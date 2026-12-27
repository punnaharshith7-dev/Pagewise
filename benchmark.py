"""Measure two methods in fresh processes. Use the human review in the evaluation sheet for interpretation."""
from engine import Assistant, BASE
import json, sys, subprocess, time, platform, psutil, statistics, csv

def test(hybrid):
    bot = Assistant()
    bot.ask('How does course mapping work?', hybrid)
    process = psutil.Process()
    rows = []
    for line in (BASE/'questions.txt').read_text(encoding='utf-8').splitlines():
        code,q,*key = line.split('|')
        out = bot.ask(q,hybrid)
        if key:
            ref,pages,checks = key
            correct = str(out['page']) in pages.split(',') and all(
                any(piece in out['answer'].lower() for piece in term.split('/')) for term in checks.split(';'))
        else:
            ref,pages,correct = 'Abstain', '', out['page'] is None
        rows.append(dict(id=code,question=q,reference=ref,expected_pages=pages,**out,
                         score=int(correct),unsupported=int(bool(out['page']) and not correct),
                         rss_mib=round(process.memory_info().rss/1048576,2)))
    return rows

if __name__=='__main__':
    if len(sys.argv)>1:
        print(json.dumps(test(sys.argv[1]=='hybrid')))
    else:
        target=BASE/'runs'
        target.mkdir(exist_ok=True)
        for name in ['dense','hybrid']:
            rows=json.loads(subprocess.check_output([sys.executable,__file__,name]))
            with (target/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
                w=csv.DictWriter(f,fieldnames=rows[0].keys())
                w.writeheader()
                w.writerows(rows)
            print(name, sum(r['score'] for r in rows), '/ 25 | unsupported proxy',sum(r['unsupported'] for r in rows),
                  '| mean ms',round(statistics.mean(r['ms'] for r in rows),2),
                  '| max sampled MiB',max(r['rss_mib'] for r in rows))
        print(platform.system(),platform.machine(),platform.python_version())
