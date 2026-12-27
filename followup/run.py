"""Use the unchanged Pagewise runner on a temporary copy. Usage: python followup/run.py"""
from pathlib import Path
import sys,subprocess,shutil,tempfile,os,json,csv,urllib.request,time
here=Path(__file__).resolve().parent
project=here.parent
out=here/'results'
origin='http://127.0.0.1:8766'
out.mkdir(exist_ok=True)
env=dict(os.environ,HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
with tempfile.TemporaryDirectory() as tmp:
    run=Path(tmp)
    for name in ('encoder.py','engine.py','app.py','benchmark.py','score.py','index.html','universities.csv'):
        shutil.copyfile(project/name,run/name)
    shutil.copytree(project/'index',run/'index')
    shutil.copyfile(here/'questions.txt',run/'questions.txt')
    for command in ['benchmark.py','score.py']:
        subprocess.run([sys.executable,command],cwd=run,env=env,check=True)
    for name in ('dense.csv','hybrid.csv','Evaluation.csv'):
        shutil.copyfile(run/'runs'/name,out/name)
    # Check the same hybrid responses through the app on loopback.
    rows=list(csv.DictReader((out/'hybrid.csv').open(encoding='utf-8-sig')))
    assert len(rows)==25
    http=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    server=subprocess.Popen([sys.executable,'app.py','--no-browser'],cwd=run,env=env,stdout=subprocess.PIPE,text=True)
    try:
        assert 'Pagewise is ready' in server.stdout.readline(), 'Close any other Pagewise server first'
        assert 'Pagewise' in http.open(origin+'/',timeout=10).read().decode()
        for r in rows:
            req=urllib.request.Request(origin+'/ask',data=json.dumps({'q':r['question']}).encode(),
                                       headers={'Origin':origin,'Content-Type':'application/json'})
            result=json.load(http.open(req,timeout=30))
            assert result['answer']==r['answer'] and str(result['page'] or '')==r['page'],r['id']
            if result['page']:
                assert r['answer'] in result['context']
        print('All 25 browser API responses matched the hybrid benchmark.')
    finally:
        server.terminate()
        server.wait(timeout=20)
