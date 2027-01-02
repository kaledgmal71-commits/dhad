# محلِّل أسانيد صغير: يستخرج أسماء الرواة من سؤال التخريج، ويحلّها إلى سجلات جدول الرواة (تقريب التهذيب)، ويفكّ الالتباس بتناسق الطبقات على امتداد السند (فيتربي).
import re, collections
import variant_lib as V
TAB = {'الاولي': 1, 'الثانيه': 2, 'الثالثه': 3, 'الرابعه': 4, 'الخامسه': 5, 'السادسه': 6, 'السابعه': 7, 'الثامنه': 8, 'التاسعه': 9, 'العاشره': 10, 'الحاديه عشره': 11, 'الثانيه عشره': 12}
_Q = re.compile(r'ما حال الراوي (.+?)؟\n<\|جواب\|>\n(.*)$', re.S)
def kun(t):
    """توحيد إعراب الكنية: أبي/أبا ← أبو (الجدول يخزّن الرفع والسند يأتي مجرورًا بعد «عن»)."""
    return ['ابو' if w in ('ابي', 'ابا') and not (i + 1 < len(t) and t[i + 1] == 'بن') else w for i, w in enumerate(t)]   # «أُبيّ بن كعب» اسمٌ لا كنية
def _aliases(name):
    out = []
    for seg in re.split(r'[:؛]|،\s*وقيل\s*:?|\bوقيل\b\s*:?', name):
        t = kun(V.norm(seg).split(' '))
        if len(t) >= 2 and t != ['']: out.append(t)
    return out
def parse_table(texts):
    """texts: نصوص أمثلة rawi_hukm → قائمة سجلات {id, aliases, tab, rank, death}."""
    E = []
    for tx in texts:
        m = _Q.search(tx)
        if not m: continue
        al = _aliases(m.group(1)); a = m.group(2); tb = re.search(r'طبقته في التقريب:\s*([^.]+)\.', a); rk = re.search(r'رتبته عند ابن حجر:\s*([^.]+)\.', a); dt = re.search(r'وفاته:\s*(\d+)', a)
        if al: E.append(dict(id=len(E), aliases=al, tab=TAB.get(V.norm(tb.group(1))) if tb else None, rank=rk.group(1).strip() if rk else None, death=int(dt.group(1)) if dt else None))
    return E
def parse_index(rows):
    """سجلات narrator_index.jsonl ← نفس بنية parse_table (aliases مطبَّعة جاهزة، tab، rank، death)."""
    return [dict(id=i, aliases=[list(a) for a in r['aliases']], tab=r.get('tab'), rank=r.get('rank'), death=r.get('death'), short=r.get('short'), rel=' '.join(kun(V.norm(r['rel']).split(' '))) if r.get('rel') else None) for i, r in enumerate(rows) if r.get('aliases')]
_STOP = {'قال', 'ان', 'انه', 'يقول', 'سمعت', 'ح'}
def chain_names(question):
    """سؤال تخريج → أسماء الرواة بترتيب السند (الأحدث أولًا)، أو []."""
    m = re.search(r'خرّج الحديث:(.*?)(?:«|$)', question, re.S)
    if not m: return []
    s = re.sub(r'[؛:]\s*$', '', m.group(1).strip()); s = re.sub(r'\s+(قال|أن|أنه|يقول|سمعت)\s*$', '', s)
    names = []
    for p in re.split(r'(?:^|[\s،؛])عن\s+', ' ' + s):
        p = re.sub(r'[\u0610-\u061A\uFD3E-\uFDFF]', '', p.split('،')[0].split('؛')[0]); t = kun([w for w in V.norm(p).split(' ') if w and w not in _STOP])
        if len(t) >= 2 and t[:2] != ['رسول', 'الله'] and t[0] != 'النبي' and (not names or names[-1] != t): names.append(t)   # النبي ﷺ ليس راويًا في الجدول؛ والمكرَّر المتتالي من صياغة السؤال
    return names
class Index:
    def __init__(s, E):
        s.E = E; s.by_first = collections.defaultdict(list)
        for e in E:
            for a in e['aliases']: s.by_first[a[0]].append((e['id'], a))
    def candidates(s, q, exact=False):
        """سجلات يبدأ أحد أسمائها بالرموز q (أو يساويها تمامًا). يعيد [(id, عدد_الزائد)]."""
        out = {}
        for i, a in s.by_first.get(q[0], ()):
            if a[:len(q)] == q and (not exact or len(a) == len(q)): out[i] = min(out.get(i, 99), len(a) - len(q))
        return sorted(out.items(), key=lambda x: (x[1], x[0]))
def _cost(ta, tb):
    if ta is None or tb is None: return 0.5
    d = ta - tb; return 0.0 if d in (1, 2) else 1.0 if d in (0, 3) else 3.0
def _mention(rel, e):
    return bool(rel) and any(len(al) >= 2 and ' '.join(al) in rel for al in e['aliases'][:3])
def _linked(idx, i, j):
    """هل يذكر أحد السجلين الآخر في «علاقات الراوي» (شيخ/تلميذ)؟"""
    if i is None or j is None: return False
    a, b = idx.E[i], idx.E[j]; return _mention(a.get('rel'), b) or _mention(b.get('rel'), a)
def resolve(idx, chain, context=True, rel=False):
    """chain: قائمة رموز أسماء. يعيد لكل موضع id المختار (أو None). context=False: أخصّ اسم مطابق فقط؛ True: فيتربي على تناسق الطبقات."""
    C = [idx.candidates(q) for q in chain]
    if not context: return [c[0][0] if c else None for c in C]
    cand = [[x[0] for x in c] or [None] for c in C]; un = [{x[0]: 0.1 * min(x[1], 5) for x in c} for c in C]; tab = lambda i: idx.E[i]['tab'] if i is not None else None
    best = [{i: (un[0].get(i, 0.0), None) for i in cand[0]}]
    for p in range(1, len(cand)):
        cur = {}
        for i in cand[p]:
            opts = [(best[p - 1][j][0] + _cost(tab(j), tab(i)) + un[p].get(i, 0.0) - (1.5 if rel and _linked(idx, j, i) else 0.0), j) for j in cand[p - 1]]; cur[i] = min(opts, key=lambda o: o[0])
        best.append(cur)
    k = min(best[-1], key=lambda i: best[-1][i][0]); out = [k]
    for p in range(len(cand) - 1, 0, -1): k = best[p][k][1]; out.append(k)
    return out[::-1]
