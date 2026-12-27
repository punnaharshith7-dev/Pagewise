"""Run all three question sets against the current app without changing earlier results."""
import csv
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from rephrase import QUESTIONS, read

ROOT = Path(__file__).resolve().parent


def verify():
    original = (ROOT / 'questions.txt').read_text(encoding='utf-8').splitlines()
    rewritten = []
    for q, line in zip(QUESTIONS, original, strict=True):
        parts = line.split('|')
        parts[1] = q
        rewritten.append('|'.join(parts))
    sets = {
        'Reworded': '\n'.join(rewritten),
        'Original': '\n'.join(original),
        'Followup': (ROOT / 'followup/questions.txt').read_text(encoding='utf-8'),
    }
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        for name in ('encoder.py','engine.py','index.html','app.py','local_slm.py','benchmark.py','score.py','universities.csv'):
            shutil.copyfile(ROOT/name, project/name)
        shutil.copytree(ROOT/'index', project/'index')
        # Historical benchmark must use the original extractive application.
        app = project/'app.py'
        app.write_text(app.read_text(encoding='utf-8').replace("generate='--extractive' not in sys.argv", 'generate=False'), encoding='utf-8')
        folder = project/'followup'
        folder.mkdir()
        shutil.copyfile(ROOT/'followup/run.py', folder/'run.py')
        for label, lines in sets.items():
            print(label, flush=True)
            (folder/'questions.txt').write_text(lines, encoding='utf-8')
            subprocess.run([sys.executable, str(folder/'run.py')], cwd=project, check=True)
            rows = read(folder/'results/Evaluation.csv')
            assert len(rows) == 25
            for r in rows:
                results.append(dict(Set=label, Case=r['id'], Question=r['question'],
                                    Expected=r['reference'], Dense=int(r['A_score']),
                                    Improved=int(r['B_score']), **{k:v for k,v in r.items()
                                    if k not in ('id','question','reference','A_score','B_score')}))
    with (ROOT/'runs/10-Retrieval-Checks.csv').open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)


if __name__ == '__main__':
    verify()
