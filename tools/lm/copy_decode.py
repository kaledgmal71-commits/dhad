# تفكيك مقيَّد بالنسخ: كل اقتباس يخرجه النموذج جزء حرفي من مقطع معروض (وإلا لا يُنتَج)، والإحالة [ن] تُشتقّ من المقطع نفسه.
# السبب (ستة تقييمات للمستوى ٣): النموذج الصغير يتعثر في نسخ المقاطع الطويلة حرفيًّا (faithful في «أين ورد» ٠٫٣٨–٠٫٥١، وفي «أكمل» ٠٫٦٠–٠٫٧٦)
# ولا يتحسن بإعادة التدريب بالوصفة نفسها؛ والنسخ الحرفي ضمانٌ يمكن أن يعطيه المفكِّك لا الأوزان. النموذج يبقى صاحب قرار الامتناع والإحالة.
# لا يعتمد على torch: يأخذ دالة topk_fn(ids, k) تعيد أرقام أرجح الرموز تنازليًّا، ودالة decode.
import re
_WS = re.compile(r'\s+')
def ws(s): return _WS.sub(' ', s).strip()

def task_of(question):
    """نوع السؤال من صيغته: locate | continue | attribute | None."""
    if question.startswith('أين ورد قولهم'): return 'locate'
    if question.startswith('أكمل النص من المصادر'): return 'continue'
    if question.startswith('في أي المصادر'): return 'attribute'
    return None

def _starts(text, src):
    i = src.find(text)
    while i != -1:
        yield i
        i = src.find(text, i + 1)

def prefix_ok(text, src):
    """text يظهر في src بدايةً من أول كلمة."""
    return any(i == 0 or src[i - 1] == ' ' for i in _starts(text, src))

def valid_end(text, src):
    """text يظهر في src من أول كلمة إلى آخر كلمة كاملة."""
    return any((i == 0 or src[i - 1] == ' ') and (i + len(text) == len(src) or src[i + len(text)] == ' ') for i in _starts(text, src))

def constrained_quote(topk_fn, prefix_ids, decode, sources, is_end, max_new=64, k=64, min_words=2):
    """sources: [(ن، نص)]. يعيد (اقتباس، ن) أو (None, None). is_end(t): هل الرمز t يُنهي الاقتباس (» أو — أو نهاية النص)."""
    srcs = [(n, ws(s)) for n, s in sources]; q = []
    while len(q) < max_new:
        pick, ended = None, False
        for t in topk_fn(prefix_ids + q, k):
            if is_end(t):
                if q and '\ufffd' not in decode(q)[-1:] and any(valid_end(ws(decode(q)), s) for _, s in srcs): pick, ended = t, True; break
                continue
            txt = ws(decode(q + [t])).rstrip('\ufffd')
            if txt and any(prefix_ok(txt, s) for _, s in srcs): pick = t; break
        if pick is None or ended: break
        q.append(pick)
    words = ws(decode(q)).rstrip('\ufffd').split(' ')
    while len(words) >= min_words:
        t = ' '.join(words)
        for n, s in srcs:
            if valid_end(t, s): return t, n
        words.pop()
    return None, None

def answer(raw_ans, prompt_question, topk_fn, prefix_ids, decode, sources, is_end, open_ids=(), **kw):
    """raw_ans: الجواب الحر (greedy). امتناع أو «في أي المصادر» يبقيان كما ولّدهما النموذج؛ locate/continue يُعاد توليد الاقتباس مقيَّدًا."""
    task = task_of(prompt_question)
    if task not in ('locate', 'continue') or raw_ans.strip().startswith('لم أجد'): return raw_ans
    quote, n = constrained_quote(topk_fn, list(prefix_ids) + list(open_ids), decode, sources, is_end, **kw)
    if quote is None: return 'لم أجد هذا النص في المصادر المعروضة.'
    return ('«%s» — [%d]' % (quote, n)) if task == 'locate' else ('%s — [%d]' % (quote, n))
