"""Answer with source text only. No network requests or query logging."""
from encoder import MiniLM, np
from pathlib import Path
from collections import Counter
import math, json, re, time

BASE = Path(__file__).resolve().parent
STOP = set("""a an the of or in is if what does how many much it has have when which who should are and to from that its do can must for i at by be on as this each any with will about under after per between why their into through were would student students course courses program cse curriculum aicte recommended suggest suggested proposed given list according""".split())


def terms(text):
    return [word.removesuffix("s") if len(word)>4 else word
            for word in re.findall('[a-z]+|[0-9]+', text.lower()) if word not in STOP]


class Assistant:
    def __init__(self):
        self.model = MiniLM()
        self.chunks = json.loads((BASE/'index/passages.json').read_text(encoding='utf-8'))
        self.pages = {}
        self.offsets = []
        for page, text in self.chunks:
            tokens = text.split()
            if page in self.pages:
                self.offsets.append(len(self.pages[page])-39)
                self.pages[page].extend(tokens[39:])
            else:
                self.offsets.append(0)
                self.pages[page] = tokens
        self.vectors = np.load(BASE/'index/vectors.npy',allow_pickle=False)
        self.docs = [Counter(terms(t)) for _,t in self.chunks]
        self.df = Counter(w for d in self.docs for w in d)
        self.avg = sum(d.total() for d in self.docs)/len(self.docs)
        assert self.vectors.shape == (len(self.docs),384)

    def ask(self, question, hybrid=True):
        start = time.perf_counter()
        q = set(terms(question))
        n = len(self.docs)
        dense = self.vectors @ self.model.encode(question)
        weights = {w:math.log((n+1)/(self.df[w]+.5)) for w in q}
        denom = sum(weights.values()) or 1
        def lexical(doc):
            adjust = 1.2*(.25+.75*doc.total()/self.avg)
            return sum(v*doc[w]*2.2/(doc[w]+adjust) for w,v in weights.items() if w in doc)/denom
        rank = dense + .42*np.array([lexical(doc) for doc in self.docs]) if hybrid else dense
        query = question.lower()
        if hybrid:
            # Prefer passages showing the unit being requested, especially in tables.
            unit = re.search(r'\bhow many (hours?|weeks?|days?|credits?|students?|marks?|freshers?)\b', query)
            if unit:
                noun = unit[1].rstrip("s").replace("fresher", "student")
                pattern = re.compile(r'\b(?:\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)[\s-]+' + noun + r's?\b', re.I)
                for j in rank.argsort()[-30:]:
                    if pattern.search(self.chunks[j][1]) and dense[j] >= .28:
                        rank[j] += .32
        i = int(rank.argmax())
        page, text = self.chunks[i]
        # Extend table rows back to a nearby semester header. Finish prose at sentence boundaries.
        words = self.pages[page]
        pos = self.offsets[i]
        end = pos + len(text.split())
        for j in range(pos, max(-1,pos-61), -1):
            if words[j]=='Semester' and j+1<len(words) and re.fullmatch('[IVX]+',words[j+1]):
                pos = j
                break
        for _ in range(16):
            if not pos or words[pos-1].endswith(('.', '?', '!')):
                break
            pos -= 1
        for _ in range(23):
            if end==len(words) or words[end-1].endswith(('.', '?', '!')):
                break
            end += 1
        if hybrid:
            # Keep short tables intact and include the continuation of comparisons.
            if len(words) <= 140:
                pos, end = 0, len(words)
            elif re.search(r'\b(compare\w*|versus|both|difference\w*|differ\w*)\b', query):
                end = min(len(words), end + 45)
                for _ in range(20):
                    if end == len(words) or words[end-1].endswith('.'):
                        break
                    end += 1
        text = ' '.join(words[pos:end])
        cover = sum(weights[w] for w in q if w in self.docs[i])/denom
        # Base evidence gate. Similarity is not a probability.
        ok = bool(q and dense[i] >= .28 and (cover >= .34 or dense[i]>=.65))
        if hybrid:
            # Long conversational questions can dilute coverage despite a strong
            # multi-term match. Require at least three matching content words.
            if dense[i] >= .42 and cover >= .25 and len(q.intersection(self.docs[i])) >= 3:
                ok = True
            if re.search(r'\b(percentage|percent)\b', query) and not re.search(r'\d\s*(?:%|percent)', text, re.I):
                ok = False
            if re.search(r'\b(whatsapp|phone|mobile|telephone)\s+(?:number|no\b)', query) and not re.search(r'(?:\d[ -]?){7,}', text):
                ok = False
        return dict(page=page if ok else None,
                    answer=text if ok else 'I could not verify this in the AICTE curriculum.',
                    similarity=round(float(dense[i]),3), coverage=round(cover,3),
                    ms=round((time.perf_counter()-start)*1000,2))
