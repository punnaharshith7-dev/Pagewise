"""Run identical candidate-authored questions in baseline and local SLM modes.
Manual grading is required; quote validity is not semantic accuracy.
"""
import csv, time, threading, statistics
from pathlib import Path
import psutil
from local_slm import LocalAssistant

ROOT=Path(__file__).resolve().parent
def memory():
    own=psutil.Process()
    pids={own.pid}
    for p in own.children(recursive=True):
        pids.add(p.pid)
    for p in psutil.process_iter(['name']):
        if 'ollama' in (p.info['name'] or '').lower():
            pids.add(p.pid)
            try:
                pids.update(c.pid for c in p.children(recursive=True))
            except psutil.Error:
                pass
    total=0
    for pid in pids:
        try: total+=psutil.Process(pid).memory_info().rss
        except psutil.Error: pass
    return total/1048576

def main():
    with (ROOT/'personal_questions.csv').open(encoding='utf-8-sig',newline='') as f:
        cases=list(csv.DictReader(f))
    assert len(cases)==25, 'Exactly 25 questions required'
    assert {k:sum(c['category']==k for c in cases) for k in ('easy','hard','absent')}=={'easy':10,'hard':10,'absent':5}
    assert all(c['question'].strip() and c['expected_answer'].strip() and (c['expected_page'].strip() or c['category']=='absent') for c in cases), 'Complete your independent questions and references before running'
    assert len({c['question'].strip().casefold() for c in cases})==25
    bot=LocalAssistant()
    rows=[]
    for mode in (False,True):
        warm=bot.ask('What is the recommended curriculum?',generate=mode)
        if mode and warm.get('mode')=='local-slm-error':
            raise RuntimeError('Start Ollama and install the local model')
        for c in cases:
            samples=[memory()]
            stop=threading.Event()
            def monitor():
                while not stop.wait(.05): samples.append(memory())
            worker=threading.Thread(target=monitor,daemon=True)
            worker.start()
            t=time.perf_counter()
            try: a=bot.ask(c['question'],generate=mode)
            finally:
                elapsed=(time.perf_counter()-t)*1000
                stop.set();worker.join()
            samples.append(memory())
            rows.append(dict(**c,method='SLM' if mode else 'baseline',answer=a['answer'],page=a['page'],status=a.get('mode'),ms=round(elapsed,2),sampled_total_rss_mib=round(max(samples),2),correct='',unsupported='',citation_correct='',failure_notes=''))
    with (ROOT/'personal_results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    for method in ('baseline','SLM'):
        group=[r for r in rows if r['method']==method]
        print(method,'mean ms',round(statistics.mean(r['ms'] for r in group),2),'max sampled RSS MiB',max(r['sampled_total_rss_mib'] for r in group))
    print('Grade all outputs against the frozen references before reporting accuracy. RSS includes running Ollama processes even in baseline; shared pages may be counted twice. This is not system RAM or a true instantaneous peak.')
if __name__=='__main__': main()
