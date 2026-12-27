"""Reproduce the rewording test using the installed Pagewise environment.

Run python rephrase.py from the repository after closing the local server.
ChatGPT/Codex drafted the test cases and review notes. The reference run
used Linux. The program measures the machine that runs it.
"""
import csv
import platform
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
QUESTIONS = [
  "How many weeks do first-year students spend in the mandatory induction programme?",
  "Who was the chairman of the committee that designed the CSE curriculum?",
  "How many credits are proposed for the entire four-year B.Tech in CSE?",
  "How often is our branch supposed to arrange an industrial visit?",
  "If I fail because of low attendance, what grade do I get and do I have to repeat the course?",
  "How many hours are set aside for Universal Human Values I during induction?",
  "I saw HCI in the list of micro-specializations. What does it stand for?",
  "In which semester would I study Biology under the course code BSC-701?",
  "How many marks is each course worth, regardless of its credits?",
  "If the online provider handles the exams too, how many credits can I earn under Mode 4?",
  "To earn one credit, how many hours a week would I spend in a lecture compared with a practical class?",
  "How are marks split between internal assessment and the end-semester exam for theory subjects and practicals?",
  "When do we attend the winter break workshop, how long does it last and what is it meant to prepare us for?",
  "During induction, how many freshers does a faculty mentor guide compared with a senior student buddy?",
  "If I want to leave B.Tech with a BSc in Computer Science, how many years must I complete and what share of the total credits and core courses do I need?",
  "After taking the BSc exit, how soon should I re-enrol to transfer all my credits, and how are credits reviewed if I come back later?",
  "How much of our syllabus should an online course cover, and what can an affiliated college do about the missing topics?",
  "Is there a credit limit for Modes 1 and 2, and what is the combined limit for Modes 3 and 4?",
  "For accreditation, how many students taking an online course count as one extra full-time faculty member in Mode 3 compared with Mode 4?",
  "Which core courses must every CSE programme include, and who decides whether an additional core course can be offered as an elective?",
  "What is the security deposit for a first-year hostel room at MGIT?",
  "When is the last day to pay the sixth-semester exam fee at MGIT in 2027?",
  "What exact minimum CGPA does AICTE require nationwide for the BSc exit?",
  "Which laptop brand do I have to buy for the machine learning lab?",
  "What minimum salary package is guaranteed to every CSE student during campus placements?"
]

# Explanations of the reviewed run. Suppress notes when retrieval changes.
REVIEW = {
    'E02': ('0','0','5','5','The excerpt starts below the chair’s name and includes a different chairman at Cognizant. Include the committee heading and first row.'),
    'E06': ('0','0','73','73','Both methods returned the UHV-II syllabus. Match the module number and look for the hours in the induction schedule on page 184.'),
    'H02': ('0','1','20','19','Dense search gives the grade table. Hybrid search finds both assessment splits.'),
    'H03': ('0','0','','','Both methods declined. Search for the workshop under mandatory visits on page 19 before declining.'),
    'H04': ('0','0','181','181','Page 181 explains mentoring without group sizes. Check page 186 for both numbers.'),
    'H07': ('0','1','193','193','Dense search stops at 80%. Hybrid search also finds the options for covering the gap.'),
    'H09': ('0','0','194','194','The excerpt stops after Mode 4. Include the next sentence for the 200 students in Mode 3.'),
}
KEY = {
    'E10': 'The proposed limit for Mode 4 alone is 8 credits.',
    'H02': 'Theory uses 40% internal and 60% final. Practicals use 60% internal and 40% final.',
    'H05': 'At least 3 years, 75% of credits and all CSE core courses. The institution may also set a CGPA condition.',
    'H06': 'The suggested window for full transfer is 3 years. Later transfers depend on curriculum changes.',
    'H07': 'Typically 80%. Affiliated colleges can require a closer match or arrange local or visiting faculty to teach gaps.',
    'H08': 'No proposed limit for Modes 1 and 2. Modes 3 and 4 together can account for 40% of credits in this edition.',
    'H09': '200 students in Mode 3 or 100 students in Mode 4 per additional full-time equivalent.',
    'H10': 'Essential core is compulsory. Institutions decide whether additional core courses are core or elective.',
    'U01': 'Decline. No campus hostel deposit is given.',
    'U02': 'Decline. No MGIT exam fee deadline is given.',
    'U03': 'Decline. The institution may specify a CGPA requirement. No national figure is given.',
    'U04': 'Decline. The document requires no particular laptop brand.',
    'U05': 'Decline. There is no guaranteed placement salary.',
}


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def run():
    original = (ROOT/'questions.txt').read_text(encoding='utf-8').splitlines()
    assert len(original) == len(set(QUESTIONS)) == len(QUESTIONS) == 25
    lines = []
    for line, wording in zip(original, QUESTIONS, strict=True):
        parts = line.split('|')
        parts[1] = wording
        lines.append('|'.join(parts))
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        folder = project/'test'
        folder.mkdir()
        for f in ['app.py','index.html','engine.py','encoder.py','benchmark.py','score.py','universities.csv']:
            shutil.copyfile(ROOT/f, project/f)
        shutil.copytree(ROOT/'index', project/'index')
        shutil.copyfile(ROOT/'followup/run.py', folder/'run.py')
        (folder/'questions.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        subprocess.run([sys.executable, str(folder/'run.py')], cwd=project, check=True)
        data = read(folder/'results/Evaluation.csv')
    base = read(ROOT/'runs/Evaluation.csv')
    rows = []
    for a, r in zip(base, data, strict=True):
        key = r['id']
        assert a['id'] == key
        note = REVIEW.get(key)
        match = (r['A_score'],r['B_score'],r['A_page'],r['B_page'])
        row = {
            'Case': key, 'Type': {'E':'Easy','H':'Hard','U':'Outside document'}[key[0]],
            'Reworded question': r['question'], 'Expected answer': KEY.get(key,r['reference']),
            'Dense score (0 or 1)': r['A_score'], 'Hybrid score (0 or 1)': r['B_score'],
            'Review and next fix': note[4] if note and note[:4]==match else '',
            'Reference PDF pages': ' / '.join(r['expected_pages'].split(',')),
            'Dense page': r['A_page'], 'Hybrid page': r['B_page'],
            'Dense answer': r['A_answer'], 'Hybrid answer': r['B_answer'],
            'Dense ms': r['A_ms'], 'Hybrid ms': r['B_ms'],
            'Dense RSS MiB': r['A_rss_mib'], 'Hybrid RSS MiB': r['B_rss_mib'],
            'Dense insufficient excerpt': r['A_unsupported'], 'Hybrid insufficient excerpt': r['B_unsupported'],
            'Original question': a['question'], 'Original dense score': a['A_score'],
            'Original hybrid score': a['B_score'], 'Run environment': f'{platform.system()} {platform.machine()} / Python {platform.python_version()}',
        }
        rows.append(row)
    target = ROOT/'runs/09-Reworded-Questions.csv'
    with target.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print('Retrieval    Passed   Mean ms   Max RSS MiB   Correct refusals')
    for mode in ['Dense','Hybrid']:
        score = mode+' score (0 or 1)'
        hits = sum(int(row[score]) for row in rows)
        refusals = sum(int(row[score]) for row in rows if row['Case'].startswith('U'))
        avg = statistics.mean(float(row[mode+' ms']) for row in rows)
        rss = max(float(row[mode+' RSS MiB']) for row in rows)
        print(f'{mode:<12} {hits}/25    {avg:.2f}     {rss:.2f}        {refusals}/5')
    print('Saved',target)


if __name__ == '__main__':
    run()
