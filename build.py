"""Optional rebuild. Pass the 214-page AICTE PDF as argv[1]. Requires Poppler."""
from encoder import MiniLM, np
from pathlib import Path
import hashlib, subprocess, sys, re, json
root = Path(__file__).resolve().parent / 'index'
pdf = Path(sys.argv[1])
if hashlib.sha256(pdf.read_bytes()).hexdigest() != '5c4bd3b16c2865fbbf1b37651e639f009676153247283c5cc44ba5a6341ed410':
    raise ValueError('Source file changed. Check the edition before reindexing.')
pages = subprocess.check_output(['pdftotext','-layout',str(pdf),'-']).decode().split('\f')[:214]
assert len(pages) == 214
chunks = []
for i, page in enumerate(pages, 1):
    lines = [' '.join(l.split()) for l in page.splitlines() if l.strip()]
    if lines and 'AICTE Model Curriculum' in lines[0]:
        lines.pop(0)
    if lines and lines[-1].isdigit():
        lines.pop()
    words = ' '.join(lines).split()
    for start in range(0,len(words),43):
        span = words[start:start+82]
        if len(span) >= 5:
            chunks.append([i,' '.join(span)])
        if start+82 >= len(words):
            break
root.mkdir(exist_ok=True)
(root/'passages.json').write_text(json.dumps(chunks,ensure_ascii=False),encoding='utf-8')
net=MiniLM()
print(len(chunks), 'passages', flush=True)
np.save(root/'vectors.npy',np.stack([net.encode(t) for _,t in chunks]))
