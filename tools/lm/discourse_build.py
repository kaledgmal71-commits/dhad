# أمثلة من خطاب الكتب نفسه (عيّنات صفحات متتالية، لا كتب كاملة): «فتوى» (سؤال ← جواب حرفي) و«ترجيح» (سياق فيه خلاف ← موضع ترجيح المصنِّف).
# المصدر يُذكر في السؤال لا في الجواب: لا يُطلب من النموذج أن يعزو من ذاكرته. الجواب نص حرفي من الكتاب.
import re, sys
sys.path.insert(0, __file__.rsplit('/', 1)[0] if '/' in __file__ else '.')
from sft_data import QTAG, ATAG
def clean(t):
    t = re.sub(r'<[^>]+>', ' ', t or ''); t = re.sub(r'\(¬[\d٠-٩]+\)|¬[\d٠-٩]+', '', t)
    return re.sub(r'\s+', ' ', t).strip()
def title_of(book_dir):
    t = re.sub(r'^\d+__', '', book_dir); return t.replace('-', ' ').strip()
def cut(words, n):
    if len(words) <= n: return ' '.join(words)
    s = ' '.join(words[:n]); i = max(s.rfind('. '), s.rfind('؟ '), s.rfind('، '))
    return s[:i + 1].strip() if i > len(s) * .5 else s
QM = re.compile(r'\((?:ما قولكم|ما قول|س|سؤال|السؤال)\)|(?:^|(?<=[.؟!] ))(?:وسئل|سئل|سُئل|وسُئل)\b|(?:^|(?<=[.؟!] ))(?:السؤال|س)\s*:\s*(?=[\u0621-\u064A])')
AM = re.compile(r'\((?:الجواب|ج)\)|(?:^|(?<= ))(?:فأجاب|الجواب:)|(?<= )(?:الجواب|ج)\s*:\s*(?=[\u0621-\u064A])')
def fatwa(text, title):
    qs = [(m.start(), m.end()) for m in QM.finditer(text)]; ans = [(m.start(), m.end()) for m in AM.finditer(text)]
    for i, (qs0, qe) in enumerate(qs):
        nxt = qs[i + 1][0] if i + 1 < len(qs) else len(text)
        a = next(((s, e) for s, e in ans if e > qe and s < nxt), None)
        if not a or a[0] - qe > 1500: continue
        q = text[qe:a[0]].strip(' :-'); an = text[a[1]:min(nxt, a[1] + 2500)].strip(' :-')
        qw, aw = q.split(), an.split()
        if not (5 <= len(qw) <= 120 and len(aw) >= 12) or any(c in q + an for c in '«»'): continue
        yield dict(task='fatwa', shard='discourse', text=QTAG + '\nما أجاب به صاحب «' + title + '» عن هذا السؤال؟\n' + ' '.join(qw) + '\n' + ATAG + '\n' + cut(aw, 200))
SPLIT = re.compile(r'(?<=[.؟!؛]) +')
TJ = re.compile(r'^[وف]?(?:الراجح|الأرجح|الصحيح|الأظهر|الأقرب|المختار|الصواب|الأصح)\b')
DV = re.compile(r'اختلف|قولان|وجهان|روايتان|أقوال|وقيل|وقال|فقال|وذهب|ذهب')
def tarjih(text, title):
    ss = SPLIT.split(text)
    for i, s in enumerate(ss):
        if not TJ.match(s.strip()) or i < 2: continue
        ctx = []; n = 0
        for p in reversed(ss[max(0, i - 8):i]):
            n += len(p.split())
            if n > 140: break
            ctx.insert(0, p)
        c = ' '.join(ctx); a = s + (' ' + ss[i + 1] if i + 1 < len(ss) and len(s.split()) < 15 else '')
        if len(c.split()) < 25 or not DV.search(c) or any(x in c + a for x in '«»') or len(a.split()) > 70 or len(a.split()) < 4: continue
        yield dict(task='tarjih', shard='discourse', text=QTAG + '\nأكمل موضع الترجيح في هذا النص من «' + title + '»:\n' + c + '\n' + ATAG + '\n' + a)
OBJ = re.compile(r'(?:فإن قيل|فإن قلت|فإن قال قائل|فإن اعترض|ولقائل أن يقول)\s*[:،]?\s*(?P<q>[^.؟]{15,350}[.؟])\s*(?P<a>(?:قلنا|قلت|فالجواب|والجواب|فنقول|فيقال)\s*[:،]?\s*[^.؟]{15,400}[.؟])')
def ijaba(text, title):
    for m in OBJ.finditer(text):
        q, an = m.group('q').strip(), m.group('a').strip()
        if not (5 <= len(q.split()) <= 80 and 8 <= len(an.split()) <= 120) or any(c in q + an for c in '«»') or re.search(r'مسألة\s*:|\d+\s*-\s', an): continue
        st = max(0, m.start() - 420); pre = text[st:m.start()]
        if st > 0:
            i = min([j for j in (pre.find('. '), pre.find('؟ ')) if j >= 0] or [-2]); pre = pre[i + 2:]
        ctx = pre.strip()
        ctx = ' '.join(ctx.split()[-60:])
        yield dict(task='ijaba', shard='discourse', text=QTAG + '\nأجب عن هذا الاعتراض كما أجاب صاحب «' + title + '»:\n' + (ctx + '\n' if len(ctx.split()) >= 10 else '') + 'فإن قيل: ' + q + '\n' + ATAG + '\n' + an)
def rows(text, book_dir):
    t = clean(text); title = title_of(book_dir)
    yield from fatwa(t, title); yield from tarjih(t, title); yield from ijaba(t, title)
