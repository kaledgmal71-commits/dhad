# بيانات الضبط المسنود بالمصادر: صيغة واحدة للتدريب والتقييم (والمتصفح لاحقًا بنسخة JS مطابقة).
# المقاطع المسترجعة من المكتبة تُوضع في السياق، والجواب ينقل منها حرفيًا ويحيل برقم [ن]، أو يمتنع إن لم يجد.
# (القياس NB-1 أثبت أن الأوزان الصغيرة لا تحفظ النصوص المنسوبة؛ فالتعلُّم المطلوب هو النقل من السياق لا الاستحضار.)
# الملف بلا اعتماد على torch ولا tokenizers ليُختبر محليًّا.
import json, re, random, zlib, collections
OPEN, QTAG, ATAG = '<|مصادر|>', '<|سؤال|>', '<|جواب|>'
ABSTAIN = 'لم أجد هذا النص في المصادر المعروضة.'
_WS = re.compile(r'\s+')
def ws(s): return _WS.sub(' ', s).strip()
def short(t, n=7): return ' '.join(t.split()[:n])

def render(sources, q):
    """sources: [(عنوان، نص)] → السياق كله حتى علامة الجواب (يُولَّد بعدها)."""
    return OPEN + '\n' + '\n'.join('[%d] %s: %s' % (i + 1, t, x) for i, (t, x) in enumerate(sources)) + '\n' + QTAG + '\n' + q + '\n' + ATAG + '\n'

def split_text(text):
    """نص مثال كامل → (السياق، الجواب)."""
    k = text.index('\n' + ATAG + '\n') + len(ATAG) + 2
    return text[:k], text[k:]

def sources_of(prompt):
    """يستخرج {ن: نص المقطع} من السياق. كل مقطع في سطر واحد: «[ن] عنوان: نص»."""
    body = prompt.split('\n' + QTAG + '\n', 1)[0]
    out = {}
    for ln in body.split('\n')[1:]:
        m = re.match(r'^\[(\d+)\] (.*)$', ln)
        if m: out[int(m.group(1))] = m.group(2)
    return out

_Q = re.compile(r'«([^»]+)»')
def judge(task, prompt, gold, pred):
    """يحكم على جواب مولَّد. يعيد قاموسًا من 0/1: faithful (كل ما بين «» أو المنقول موجود حرفيًّا في مقطع)،
    source_ok (الإحالة [ن] صحيحة)، exact (مطابق للمرجع)، abstained (امتنع)، وresponded (أجاب بصيغة مفهومة)."""
    srcs = sources_of(prompt); pred = pred.strip(); gold = gold.strip()
    ab = int(pred.startswith('لم أجد'))
    r = dict(abstained=ab, exact=int(pred == gold), faithful=1, source_ok=0, responded=0)
    m = re.search(r'\[(\d+)\]\s*\.?\s*$', pred); n = int(m.group(1)) if m else None
    gm = re.search(r'\[(\d+)\]\s*\.?\s*$', gold); gn = int(gm.group(1)) if gm else None
    if task == 'abstain':
        r['responded'] = 1; r['source_ok'] = ab; r['faithful'] = 1; return r
    if ab: r['responded'] = 1; r['faithful'] = 1; return r        # امتناع على سؤال له جواب: أمين لكنه خطأ (يُحصى بـfalse_abstain)
    if task == 'attribute':
        r['responded'] = int(n is not None); r['source_ok'] = int(n is not None and n == gn); return r
    # locate / continue / synth: الاقتباس الحرفي
    body = pred[:m.start()].strip() if m else pred
    body = body.rstrip('—- ').strip()
    quotes = _Q.findall(body) or ([body] if body else [])
    r['responded'] = int(bool(quotes) and n is not None)
    if not quotes: r['faithful'] = 0; return r
    pool = [srcs[n]] if (n in srcs) else list(srcs.values())
    r['faithful'] = int(all(any(q.strip() in x for x in pool) for q in quotes))
    r['source_ok'] = int(n is not None and n == gn)
    return r

def summarize(items):
    """items: [(task, judge_dict)] → مقاييس إجمالية وبحسب المهمة."""
    out = {}
    for t in sorted(set(t for t, _ in items)) + ['all']:
        xs = [j for tt, j in items if t == 'all' or tt == t]
        if not xs: continue
        k = lambda f: round(sum(j[f] for j in xs) / len(xs), 4)
        out[t] = dict(n=len(xs), faithful=k('faithful'), source_ok=k('source_ok'), exact=k('exact'), abstained=k('abstained'), responded=k('responded'))
    return out

def from_distill(rows, rnd, max_dist_words=50):
    """صفوف التجربة ٨ (messages) → [(task, prompt, answer)] بالصيغة الموحَّدة، مع مشتِّتات من مقاطع أخرى.
    لا يُقبل إلا ما كان كل اقتباس فيه حرفيًّا (بعد توحيد المسافات فقط) في مقطعه."""
    pool = []
    for r in rows:
        try:
            u = r['messages'][1]['content']; m = re.match(r'المصدر:\n(.*)\n\nالسؤال: (.*)$', u, re.S)
            if not m: continue
            text, q = ws(m.group(1)), ws(m.group(2)); a = ws(re.sub(r'\n— .*$', '', r['messages'][2]['content'], flags=re.S))
            qs = _Q.findall(a)
            if not qs or not all(ws(x) in text for x in qs): continue
            pool.append((short(r.get('source', '')), text, q, a))
        except Exception: continue
    out = []
    for (t, text, q, a) in pool:
        items = [(t, text)]
        for _ in range(rnd.choice([0, 1, 1, 2])):
            t2, x2, _q, _a = rnd.choice(pool); items.append((t2, ' '.join(x2.split()[:max_dist_words])))
        k = rnd.randrange(len(items)); items[0], items[k] = items[k], items[0]
        out.append(('synth', render(items, q), '%s [%d]' % (a, k + 1)))
    return out

def mask_example(p_ids, a_ids, eos, T):
    """رموز السياق والجواب → (x، y) للتدريب: الهدف على الجواب وعلامة النهاية فقط (−100 فيما سواهما). يعيد None إن زاد الطول عن T+1."""
    ids = list(p_ids) + list(a_ids) + [eos]
    if len(ids) > T + 1 or not a_ids or not p_ids: return None
    x, y = ids[:-1], ids[1:]
    for i in range(len(p_ids) - 1): y[i] = -100
    return x, y

def is_heldout(prompt):
    """المحجوز للتقييم: التجزئة نفسها التي يستعملها train.py لعزل أمثلة التحقق عن التدريب."""
    return zlib.crc32(prompt[-80:].encode()) % 100 == 0

def eval_heldout(gen, rows, n=300):
    """rows: [{task,text}]؛ gen(prompt)→جواب مولَّد. يحكم على المحجوز فقط ويعيد summarize (مقاييس إجمالية وبحسب المهمة)."""
    items = []
    for r in rows:
        pr, an = split_text(r['text'])
        if not is_heldout(pr): continue
        items.append((r['task'], judge(r['task'], pr, an, gen(pr))))
        if len(items) >= n: break
    return summarize(items)


DEFAULT_EXTRA = 'kaledgmal/nawa-books-private:musnad/musnad_sft.jsonl,kaledgmal/nawa-books-private:musnad/takhrij_sft.jsonl,kaledgmal/nawa-books-private:narrators/narrators_sft.jsonl,kaledgmal/nawa-books-private:discourse/discourse_sft.jsonl,kaledgmal/nawa-books-private:lexicon/lexicon_sft.jsonl'

def extra_rows(spec, fetch, log=print):
    """أمثلة ضبط إضافية من ملفات في مستودعات أخرى: spec = «مستودع:مسار» مفصولة بفواصل؛ fetch(مستودع، مسار)→ملف محلي.
    تفشل بصمت منبَّهة (لا توقف التدريب): تُطبع رسالة واضحة بدل أن يمضي التدريب دون أن يُعرَف أن الأمثلة غابت."""
    for item in [x.strip() for x in (spec or '').split(',') if x.strip()]:
        repo, _, path = item.partition(':'); n = bad = 0
        try:
            for ln in open(fetch(repo, path), encoding='utf8'):
                try: r = json.loads(ln); split_text(r['text'])
                except Exception: bad += 1; continue
                n += 1; yield r
        except Exception as e:
            log('تعذّر تحميل الأمثلة الإضافية %s: %r' % (item, e)); continue
        log('أمثلة إضافية %s: %d صالحة، %d مرفوضة' % (item, n, bad))


# ---- مقياس التوليد الحر لمهمتي التخريج (takhrij) والحكم والعلة (ilal) ----
# لا مرجع «حرفي» هنا: الجواب توليد حر، فيُقاس ما يمكن التحقق منه آليًّا: أسماء المصادر والنقّاد التي ذكرها، ورقم الحديث في كل مصدر، وكلمة الحكم.
# لا يدخل في «all» لمقياس النقل الحرفي المجمَّد (judge/summarize)؛ دالتاه منفصلتان. العتبات تُسجَّل بعد أول قياس لا قبله.
_DIA = re.compile('[\u064B-\u0652\u0670\u0640]')
_AR_DIG = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
def _norm(t): return _WS.sub(' ', _DIA.sub('', t).replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ى', 'ي').replace('ة', 'ه')).strip()
_VERDICTS = ('ضعيف', 'صحيح', 'حسن', 'منكر', 'ساقط', 'واه', 'موضوع', 'مرسل', 'منقطع', 'شاذ', 'متروك', 'مجهول')
def _cites(text):
    """[(اسم المصدر المطبَّع، رقم الحديث أو '')]: «المصدر» (رقم)، و«أخرجه المصدر (رقم)، والمصدر (رقم)»."""
    out = []; t = _norm(text).translate(_AR_DIG)
    for m in re.finditer(r'«([^»]{2,40})»\s*(?:\d+\s*/\s*\d+\s*)?(?:\((\d{1,6})\))?', t): out.append((m.group(1).strip(), m.group(2) or ''))
    for m in re.finditer(r'(?:^|[\s.])(?:و)?اخرجه ([^\s(«.،:]+(?: [^\s(«.،:]+){0,2}?)(?= \(\d| في |،|\.|$)(?:\s*\((\d{1,6})\))?', t): out.append((m.group(1).strip(), m.group(2) or ''))
    for m in re.finditer(r'،\s*و?([^\s(«.،:]+(?: [^\s(«.،:]+){0,2}?) \((\d{1,6})\)', t): out.append((m.group(1).strip(), m.group(2)))
    return out
def _critics(text):
    t = _norm(text); return {m.group(1).strip() for m in re.finditer(r'(?:^|[\s.-])(?:و)?قال ([^:]{2,40}?):', t)}
def _verdict(text):
    t = _norm(text)
    m = re.search(r'اسناده ([^\s؛.]+)', t)
    if m and m.group(1) in _VERDICTS: return m.group(1)
    for v in _VERDICTS:
        if v in t[:200]: return v
    return None
def _field(text, label):
    m = re.search(re.escape(label) + r':\s*([^.\n]+?)\.', _norm(text)); return m.group(1).strip() if m else None
def _titles(text):
    return {_norm(m.group(1)).strip() for m in re.finditer(r'«([^»(]+?) \(', text)}
def _f1(gold, pred):
    g = collections.Counter(_norm(gold).split()); q = collections.Counter(_norm(pred).split()); c = sum((g & q).values())
    if not c: return 0.0
    pr, rc = c / sum(q.values()), c / sum(g.values()); return 2 * pr * rc / (pr + rc)
def judge_gen(task, gold, pred):
    """أجوبة التخريج والحكم والعلة. المفاتيح: responded، cite_recall/cite_precision (أسماء المصادر)، num_hit (مطابقة رقم الحديث في مصدره)،
    critic_recall (أسماء النقّاد)، verdict_ok (كلمة الحكم). ما لا ينطبق على المهمة يُعاد None فلا يدخل المتوسط."""
    pred = pred.strip(); r = dict(responded=int(len(pred.split()) >= 5), cite_recall=None, cite_precision=None, num_hit=None, critic_recall=None, verdict_ok=None, rank_ok=None, tabaqa_ok=None, death_ok=None, src_recall=None, f1=None)
    gc, pc = _cites(gold), _cites(pred); gn = {n for n, _ in gc}; pn = {n for n, _ in pc}
    if gn: r['cite_recall'] = len(gn & pn) / len(gn)
    if pn and gn: r['cite_precision'] = len(gn & pn) / len(pn)
    gp = {(n, k) for n, k in gc if k}
    if gp: r['num_hit'] = len(gp & {(n, k) for n, k in pc if k}) / len(gp)
    if task in ('fatwa', 'tarjih', 'ijaba'): r['f1'] = round(_f1(gold, pred), 4)
    if task == 'rawi_hukm':
        for k, lab in (('rank_ok', 'رتبته عند ابن حجر'), ('tabaqa_ok', 'طبقته في التقريب')):
            g = _field(gold, lab)
            if g: r[k] = int(_field(pred, lab) == g)
        g = _field(gold, 'وفاته'); n = re.search(r'\d+', g or '')
        if n: p = re.search(r'\d+', _field(pred, 'وفاته') or ''); r['death_ok'] = int(bool(p) and p.group(0) == n.group(0))
    if task == 'rawi_jarh':
        gcr = _critics(gold); pcr = _critics(pred)
        if gcr: r['critic_recall'] = len(gcr & pcr) / len(gcr)
        gt = _titles(gold)
        if gt: r['src_recall'] = len(gt & _titles(pred)) / len(gt)
    if task == 'ilal':
        gcr = _critics(gold); pcr = _critics(pred)
        if gcr: r['critic_recall'] = len(gcr & pcr) / len(gcr)
        gv = _verdict(gold)
        if gv: r['verdict_ok'] = int(_verdict(pred) == gv)
    return r
def summarize_gen(items):
    """items: [(task, judge_gen)] → متوسط كل مقياس لكل مهمة (على الأمثلة التي ينطبق عليها فقط) مع n وn لكل مقياس."""
    out = {}
    for t in sorted(set(t for t, _ in items)):
        xs = [j for tt, j in items if tt == t]; d = dict(n=len(xs))
        for k in ('responded', 'cite_recall', 'cite_precision', 'num_hit', 'critic_recall', 'verdict_ok', 'rank_ok', 'tabaqa_ok', 'death_ok', 'src_recall', 'f1'):
            v = [j[k] for j in xs if j[k] is not None]
            if v: d[k] = round(sum(v) / len(v), 4); d['n_' + k] = len(v)
        out[t] = d
    return out
def eval_gen(gen, rows, n=120):
    """rows: [{task, text}] من أمثلة التخريج المحجوزة؛ gen(prompt)→جواب. n لكل مهمة."""
    items = []; got = {}
    for r in rows:
        if r['task'] not in ('takhrij', 'ilal', 'rawi_hukm', 'rawi_jarh', 'fatwa', 'tarjih', 'ijaba') or got.get(r['task'], 0) >= n: continue
        pr, an = split_text(r['text']); got[r['task']] = got.get(r['task'], 0) + 1
        items.append((r['task'], judge_gen(r['task'], an, gen(pr))))
    return summarize_gen(items)
