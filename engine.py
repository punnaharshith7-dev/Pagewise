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



class Sections:
    """Discover course boundaries and tables from the indexed curriculum text."""
    def __init__(self, pages):
        self.text = {p: ' '.join(words) for p, words in pages.items()}
        self.courses = {}
        self.tables = {}
        self.papers = []
        for p, s in self.text.items():
            # PDF extraction often places load and credits in the middle of a title.
            head = re.sub(r'\dL:\dT:\s*\dP\s+\d+ credits?', '', s[:210], flags=re.I)
            if head != s[:210] and re.search(r'[A-Z]+-\s*\d{3}', s[:60]):
                head = re.split(r'course objective|learning outcomes|prerequis|pedagogy|familiarity|pre-requis', head, flags=re.I)[0]
                title = re.split(r'[A-Z]+-\s*\d{3}', head, maxsplit=1)[-1]
                self.courses[p] = terms(title)
            for row in re.finditer(r'Semester ([IVX]+)\b.{0,90}?Course Title.*?Total\s+\d+', s):
                self.tables[row[1]] = (p, row[0])
            paper = re.search(r'\bPaper \d+:.+?(?=Module 1:)', s[:210])
            if paper:
                self.papers.append((p, paper[0].strip()))

    def find(self, pattern):
        for p, s in self.text.items():
            hit = re.search(pattern, s, re.I)
            if hit:
                return [(p, hit[0].strip())]
        return []

    def course(self, page, books, modules):
        stop = min((p for p in self.courses if p > page), default=page+10)
        if books:
            for p in range(page, stop):
                s = self.text.get(p, '')
                heading = re.search(r'(?:suggested |recommended )?(?:text[ /-]*(?:reference )?books?|references)\b.{0,50}?:', s, re.I)
                if heading:
                    return [(p, s[heading.start():][:1800])]
            return []
        s = self.text[page]
        if modules and re.search(r'Module (?:I|1):', s):
            result = [(page, s)]
            for p in range(page+1, stop):
                extra = self.text.get(p, '')
                if not extra.startswith('Module '):
                    break
                result.append((p, extra.split('PRACTICALS:')[0].strip()))
                if len(result) >= 3:
                    break
            return result
        overview = re.split(r'Desirable/Advanced|Detailed contents for', s, flags=re.I)[0].strip()
        if 45 <= len(overview.split()) <= 260:
            return [(page, overview)]
        words = s.split()
        end = min(len(words), 145)
        while end < min(190, len(words)) and not re.search(r'[a-zA-Z]\.$',words[end-1]):
            end += 1
        return [(page, ' '.join(words[:end]))]

    def lookup(self, q):
        # Local requests and dates should not trigger a generic course overview.
        if re.search(r'\b(fees?|costs?|salary|placement|password|contact|deadline|mgit|phone|stipend|20\d\d)\b',q):
            return []
        tokens = set(terms(q))
        listing = re.search(r'\b(subjects|courses|classes|syllabus|curriculum|modules)\b', q)
        if listing and 'semester' in q and not re.search(r'\b(exam\w*|fee\w*|dates?|when)\b', q):
            for i, (name, roman) in enumerate(zip('first second third fourth fifth sixth seventh eighth'.split(),
                                                   'I II III IV V VI VII VIII'.split()), 1):
                if re.search(rf'\b({name} semester|semester (?:{roman.lower()}|{i}))\b', q) and roman in self.tables:
                    return [self.tables[roman]]
        if listing and 'mathematic' in tokens and 'discrete' not in tokens and self.papers:
            return self.papers
        if 'credit' in tokens and re.search(r'\b(distribution|categor(?:y|ies)|breakup|allocation)\b',q):
            return self.find(r'Credit Breakup Category.*?Total\s+\d+')
        if re.search(r'\b(theory|theoretical|lectures?)\b', q) and re.search(r'\b(practical\w*|lab\w*)\b',q) and not re.search(r'mark|assessment|exam|weight',q):
            definition = self.find(r'Definition of Credit:.*?(?= B\. Range)')
            if definition and 'I' in self.tables and 'balance' in q:
                return definition + [self.tables['I']]
        if re.search(r'\bindustr(y|ial)\b', q) and re.search(r'\b(skills|exposure|visits?|workshops?|lectures?|training)\b', q):
            return self.find(r'Mandatory Visits/.*?(?= F\. Evaluation)')
        if 'mentor' in tokens and 'buddy' in tokens and re.search(r'group|size|differ|responsibilit|compare',q):
            for p,s in self.text.items():
                for sentence in re.split(r'(?<=\.) ', s):
                    if {'mentor','buddy'} <= set(terms(sentence)) and len(re.findall(r'\d+ students', sentence)) >= 2:
                        return [(p,sentence)]
        books = bool(re.search(r'\b(text\s*books?|reading list|references|bibliography)\b', q))
        modules = bool(re.search(r'\b(concepts|modules|syllabus|contents)\b', q))
        if not (books or modules or re.search(r'\b(topics|outcomes|objectives|taught|covers?)\b', q)):
            return []
        # A multi-word course name must match at least two distinct title terms.
        matches = []
        for p, title in self.courses.items():
            common = [w for w in set(title) & tokens if len(w)>2]
            if len(common) >= 2 and len(common) >= len(set(title))*.6:
                matches.append((min(q.find(w) for w in common), p))
        if not matches or (len(matches) < 2 and re.search(r'\b(differ|compare|versus)\b',q)):
            return []
        return [part for _, p in sorted(matches)[:2] for part in self.course(p, books, modules)]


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
        self.sections = Sections(self.pages)
        self.vectors = np.load(BASE/'index/vectors.npy',allow_pickle=False)
        self.docs = [Counter(terms(t)) for _,t in self.chunks]
        self.df = Counter(w for d in self.docs for w in d)
        self.avg = sum(d.total() for d in self.docs)/len(self.docs)
        assert self.vectors.shape == (len(self.docs),384)

    def ask(self, question, hybrid=True):
        start = time.perf_counter()
        if hybrid:
            query = ' '.join(question.lower().split())
            if re.search(r'\b(passwords?|passcodes?|credentials?|secret keys?)\b', query):
                return dict(page=None, answer='I could not verify this in the AICTE curriculum.',
                            similarity=None, coverage=None, ms=round((time.perf_counter()-start)*1000,2))
            evidence = self.sections.lookup(query)
            if evidence:
                result = dict(page=evidence[0][0], answer=evidence[0][1], similarity=None,
                              coverage=None, ms=round((time.perf_counter()-start)*1000,2))
                if len(evidence)>1:
                    result['sources'] = [dict(page=p, answer=s) for p,s in evidence]
                return result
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
