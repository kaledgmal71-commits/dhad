# يبني أمثلة ضبط «التخريج» من المسند المصنف المعلل: المدخل حديث (إسناده المختصر ومتنه)، والمخرج طرقه ومواضع تخريجه، أو حكمه وعلّته.
# لا سياق مسترجَع: هذه مهمة توليد مباشر بصيغة {task, shard, text} نفسها (يفصلها split_text) ليدخل التدريب مع بقية الأمثلة.
# الاستعمال: takhrij_build.py <pages.jsonl> <خروج> <محجوز>
import sys, os, re, json, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sft_data import QTAG, ATAG, ws
MARK = re.compile(r'⦗[٠-٩0-9]+⦘|\(¬[٠-٩0-9]+\)')   # علامات صفحة وإحالات حواشٍ تحريرية
HEAD = re.compile(r'(?m)^\s*([٠-٩]{1,5})\s*-\s+(?=\S)')
STEM_W, ROUTE_W, HUKM_W = 110, 230, 230
XREF = re.compile(r'(?:\s*[-–])?\s*(?:انظر|وانظر|راجع)[^.]{0,120}?(?:الحديث|الأحاديث|الأحاديث) رقم[^.]*\.')   # إحالة إلى رقم حديث آخر في الكتاب لا معنى لها خارجه
def entries(pages):
    tx = '\n'.join(MARK.sub('', p.get('body') or '') for p in pages)
    parts = HEAD.split(tx)   # [قبل، رقم، نص، رقم، نص…]
    for i in range(1, len(parts) - 1, 2):
        yield parts[i], ws(parts[i + 1].split('\n•', 1)[0])
def cut(words, limit):
    """يقتطع عند أقرب نهاية جملة/رواية قبل الحد؛ لا يعيد ما ينتهي في منتصف جملة إلا إن لم تُوجد حدود."""
    if len(words) <= limit: return ' '.join(words)
    head = ' '.join(words[:limit]); k = max(head.rfind('. '), head.rfind('.- '), head.rfind('» '))
    return head[:k + 1].strip() if k > len(head) // 2 else head
def parse(body):
    fa = body.find('- فوائد:'); fawaid = body[fa + len('- فوائد:'):].strip(' -') if fa >= 0 else ''
    main = body[:fa] if fa >= 0 else body
    k = [x for x in (main.find('أخرجه '), main.find('- وفي رواية')) if x >= 0]
    cut_at = min(k) if k else len(main)
    stem, routes = main[:cut_at].strip(' .-'), main[cut_at:].strip(' -')
    return stem, routes, fawaid
def rows(pages):
    for num, body in entries(pages):
        stem, routes, fawaid = parse(body)
        sw = stem.split()
        if len(sw) < 8 or len(sw) > STEM_W: continue
        out = []
        routes, fawaid = ws(XREF.sub(' ', routes)), ws(XREF.sub(' ', fawaid)); rw = routes.split()
        if len(rw) >= 20 and 'الحديث رقم' not in routes: out.append(('takhrij', 'خرّج الحديث: ' + stem, cut(rw, ROUTE_W)))
        fw = fawaid.split()
        if len(fw) >= 12 and 'الحديث رقم' not in fawaid: out.append(('ilal', 'ما حكم الحديث وعلّته؟ ' + stem, cut(fw, HUKM_W)))
        for t, q, a in out: yield num, dict(task=t, shard='takhrij', text=QTAG + '\n' + q + '\n' + ATAG + '\n' + a)
if __name__ == '__main__':
    src, out, hold = sys.argv[1:4]
    pages = [json.loads(l) for l in open(src, encoding='utf8') if l.strip()]
    n = h = 0; cnt = {}
    with open(out, 'w', encoding='utf8') as fo, open(hold, 'w', encoding='utf8') as fh:
        for num, r in rows(pages):
            held = zlib.crc32(num.encode()) % 50 == 0
            (fh if held else fo).write(json.dumps(r, ensure_ascii=False) + '\n'); cnt[r['task']] = cnt.get(r['task'], 0) + 1
            h += held; n += not held
    print('تخريج: تدريب', n, 'محجوز', h, cnt)
