# أدوات التجربة ١٣ (استرجاع روايات الحديث الواحد): استخراج أزواج (متن السؤال، الرواية الأخرى) من أمثلة التخريج، وتطبيع عربي، وBM25، ومقاييس الترتيب.
import math, re, collections
import numpy as np
_DIAC = re.compile('[\u064B-\u0652\u0670\u0640]'); _SYM = re.compile('[\u0610-\u061A\uFD3E-\uFDFF\u06D6-\u06ED]'); _NONW = re.compile(r'[^\u0621-\u063A\u0641-\u064A0-9 ]')
def norm(t):
    t = _SYM.sub('', _DIAC.sub('', t)); t = re.sub('[أإآٱ]', 'ا', t).replace('ى', 'ي').replace('ة', 'ه'); return re.sub(r'\s+', ' ', _NONW.sub(' ', t)).strip()
def words(t): return norm(t).split(' ') if norm(t) else []
_Q = re.compile(r'خرّج الحديث:(.*?)\n<\|جواب\|>\n(.*)$', re.S); _M = re.compile(r'«([^»]+)»'); _V = re.compile(r'^\s*وفي رواية:\s*«([^»]+)»')
def extract_pair(text, minw=5):
    """نص مثال تخريج كامل → (متن السؤال، الرواية الأولى في الجواب) أو None. الرواية المقصودة هي «وفي رواية: «…»» في أول الجواب، وهي رواية للحديث نفسه."""
    m = _Q.search(text)
    if not m: return None
    q = _M.search(m.group(1)); v = _V.match(m.group(2))
    if not q or not v: return None
    a, b = q.group(1).strip(), v.group(1).strip()
    if len(words(a)) < minw or len(words(b)) < minw or norm(a) == norm(b): return None
    return a, b
def jaccard(a, b):
    x, y = set(words(a)), set(words(b)); return len(x & y) / max(len(x | y), 1)
class BM25:
    def __init__(s, docs, k1=1.2, b=0.75):
        s.k1, s.b = k1, b; s.toks = [words(d) for d in docs]; s.N = len(docs); s.len = np.array([len(t) for t in s.toks], np.float32); s.avg = s.len.mean() if s.N else 1.0
        s.inv = collections.defaultdict(list)
        for i, t in enumerate(s.toks):
            for w, c in collections.Counter(t).items(): s.inv[w].append((i, c))
        s.idf = {w: math.log(1 + (s.N - len(p) + .5) / (len(p) + .5)) for w, p in s.inv.items()}
    def scores(s, q):
        sc = np.zeros(s.N, np.float32)
        for w in set(words(q)):
            for i, c in s.inv.get(w, ()): sc[i] += s.idf[w] * c * (s.k1 + 1) / (c + s.k1 * (1 - s.b + s.b * s.len[i] / s.avg))
        return sc
def ngram_scores(qs, docs, n=(3, 4, 5)):
    """تشابه جيب التمام على n-غرامات الحروف (tf-idf) — خط أساس ثانٍ يلتقط الاشتقاق والتصريف. يعيد مصفوفة (len(qs), len(docs))."""
    def grams(t):
        t = ' ' + norm(t) + ' '; return collections.Counter(t[i:i + k] for k in n for i in range(len(t) - k + 1))
    D = [grams(d) for d in docs]; df = collections.Counter(g for d in D for g in d); N = len(D)
    idf = {g: math.log((1 + N) / (1 + c)) + 1 for g, c in df.items()}
    def vec(c): v = {g: (1 + math.log(x)) * idf.get(g, math.log(1 + N) + 1) for g, x in c.items()}; z = math.sqrt(sum(x * x for x in v.values())) or 1.0; return {g: x / z for g, x in v.items()}
    DV = [vec(d) for d in D]; inv = collections.defaultdict(list)
    for i, v in enumerate(DV):
        for g, x in v.items(): inv[g].append((i, x))
    out = np.zeros((len(qs), N), np.float32)
    for r, q in enumerate(qs):
        for g, x in vec(grams(q)).items():
            for i, y in inv.get(g, ()): out[r, i] += x * y
    return out
def ranks_of_gold(S, gold):
    """S: (nq, nd) درجات؛ gold[i] = فهرس الوثيقة الصحيحة. يعيد رتبة الصحيحة (١ = الأولى) لكل استعلام."""
    g = S[np.arange(len(gold)), gold][:, None]; return 1 + (S > g).sum(1)
def metrics(r):
    r = np.asarray(r); return dict(n=int(len(r)), r1=round(float((r <= 1).mean()), 4), r5=round(float((r <= 5).mean()), 4), r10=round(float((r <= 10).mean()), 4), mrr=round(float((1 / r).mean()), 4))
def rrf(*Ss, k=60):
    """دمج بالرتب المتبادلة: كل S مصفوفة درجات (nq, nd)."""
    out = 0
    for S in Ss: rk = (-S).argsort(1).argsort(1) + 1; out = out + 1.0 / (k + rk)
    return out
