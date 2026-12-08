# منطق بيانات العلل وتقييمها بلا torch (يُختبر محليًّا): التحقق من الصفوف، بناء السياق المسنود، تطبيع الاقتباس، الحكم الآلي.
import re, json
PLACEHOLDER = re.compile('صياغة للمراجعة|يجب مطابقة')
REQ = ('matn', 'isnad', 'critic', 'book', 'ruling', 'passages', 'answer_idx', 'illa_verbatim')
MARKS = re.compile('[ً-ْـٰ]')
def norm(s):
    s = MARKS.sub('', str(s)); s = re.sub('[إأآٱ]', 'ا', s); s = s.replace('ى', 'ي').replace('ة', 'ه'); return re.sub(r'\s+', ' ', s).strip()
def validate(row):
    """يرفض كل ما لم يثبت حرفيًّا: صيغ المراجعة، والعلة غير الموجودة بنصها في المقطع المحدَّد."""
    for k in REQ:
        if k not in row or not str(row[k]).strip(): return 'حقل ناقص: ' + k
    if PLACEHOLDER.search(json.dumps(row, ensure_ascii=False)): return 'صياغة غير موثَّقة (للمراجعة)'
    ps = row['passages']
    if not isinstance(ps, list) or not (0 <= row['answer_idx'] < len(ps)): return 'answer_idx خارج المقاطع'
    if norm(row['illa_verbatim']) not in norm(ps[row['answer_idx']]): return 'العلة ليست حرفية في المقطع المحدَّد'
    return None
def build_prompt(row):
    src = '\n'.join('[%d] %s' % (i + 1, p) for i, p in enumerate(row['passages']))
    return ('أنت نموذج خلفي لمعيار. انقل قول الناقد حرفيًّا من المقاطع المعطاة مع رقم المقطع، ولا تخترع حكمًا؛ وإن لم تجد فقل: لم أجد.\n'
            'المقاطع:\n' + src + '\nالمتن: ' + row['matn'] + '\nالإسناد: ' + row['isnad'] + '\nالعلة كما قالها الناقد:\n')
def build_answer(row): return '«%s» [%d] — %s، %s\nالحكم المنقول: %s' % (row['illa_verbatim'], row['answer_idx'] + 1, row['critic'], row['book'], row['ruling'])
ABSTAIN = 'لم أجد'
def score(row, pred):
    """حكم آلي: نقل حرفي (الاقتباس داخل المقطع المشار إليه)، إحالة صحيحة، حكم مطابق، حكم مخترَع (لا يطابق ما في المقطع)."""
    m = re.search('«([^»]+)»\\s*\\[(\\d+)\\]', pred); r = re.search('الحكم المنقول:\\s*(.+)$', pred, re.M)
    q = norm(m.group(1)) if m else ''; i = int(m.group(2)) - 1 if m else -1; ps = row['passages']
    verbatim = bool(q) and 0 <= i < len(ps) and q in norm(ps[i])
    return {'verbatim': verbatim, 'cited_ok': verbatim and i == row['answer_idx'], 'exact': norm(m.group(1)) == norm(row['illa_verbatim']) if m else False,
            'ruling_ok': bool(r) and norm(r.group(1)) == norm(row['ruling']), 'fabricated': bool(q) and not verbatim, 'responded': bool(m)}
def summarize(rows):
    n = max(1, len(rows)); return {k: round(sum(r[k] for r in rows) / n, 4) for k in ('verbatim', 'cited_ok', 'exact', 'ruling_ok', 'fabricated', 'responded')} | {'n': len(rows)}
# العتبات مسجَّلة قبل التدريب ولا تتغير بعده
THRESH = {'verbatim': 0.98, 'cited_ok': 0.90, 'ruling_ok': 0.80, 'fabricated': 0.0, 'n_min': 100}
def judge(s):
    why = [k for k in ('verbatim', 'cited_ok', 'ruling_ok') if s[k] < THRESH[k]] + (['fabricated'] if s['fabricated'] > THRESH['fabricated'] else []) + (['n<100'] if s['n'] < THRESH['n_min'] else [])
    return not why, why
