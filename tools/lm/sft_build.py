# يبني بيانات ضبط الإجابة المسنودة بالمصادر لنموذج نواة (الصيغة في sft_data.py).
# كل مثال يضع مقاطع من المكتبة في السياق (٢–٤ مقاطع، أحدها الصحيح)، فيتعلّم النموذج: تحديد موضع نص في المقاطع، ونقله حرفيًّا،
# والإحالة برقم المصدر [ن] (يُحوَّل برمجيًّا إلى عزو كامل)، وإكمال نص من بدايته، والامتناع حين لا يكون النص في المصادر.
# لا يُطلب منه استحضار نص من أوزانه. الأمثلة تُنتقى بحيث يكون المفتاح فريدًا في المقاطع (لا التباس) وغائبًا تمامًا في حالة الامتناع.
# المدخل: ملفات الفهرس المسطّح (.cix/.chk). المخرج: JSONL {task, shard, text}؛ والمحجوز للتقييم (مقاطع مفصولة بالتجزئة) في ملف ثانٍ.
# الاستعمال: sft_build.py <مجلد> <خروج> <جزء> <عدد> [<محجوز>]   ومتغير WORDS لطول المقطع بالكلمات (افتراضي ٧٥).
import sys, os, json, struct, zlib, random, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sft_data import render, short, ws, ABSTAIN
src, out, shard, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
hold_out = sys.argv[5] if len(sys.argv) > 5 else None
W = int(os.environ.get('WORDS') or 75)
NOQ = os.environ.get('NO_GUILLEMETS') == '1'
rnd = random.Random(20261129 + sum(map(ord, shard)))
cix = open(f'{src}/nawa_{shard}.cix', 'rb').read(); chk = open(f'{src}/nawa_{shard}.chk', 'rb')
N = len(cix) // 4 - 1; offs = struct.unpack('<%dI' % (N + 1), cix)
def rec(i):
    chk.seek(offs[i]); b = chk.read(offs[i + 1] - offs[i]); ml = b[0] | (b[1] << 8)
    m = b[2:2 + ml].decode('utf8').split('\x1f'); return dict(title=m[0], words=ws(zlib.decompress(b[2 + ml:]).decode('utf8')).split())
def held(i): return zlib.crc32(('%s:%d' % (shard, i)).encode()) % 50 == 0
def pick(pool_held):
    for _ in range(60):
        i = rnd.randrange(N)
        if held(i) == pool_held:
            r = rec(i)
            if len(r['words']) >= max(40, W // 2): return i, r
    return None, None
def window(r):   # نافذة من المقطع بطول W كلمة (أو أقل في آخره)
    s = rnd.randint(0, max(0, len(r['words']) - W)); return r['words'][s:s + W]
def count(key, joined): return sum(j.count(key) for j in joined)
TASKS = [('locate', .35), ('attribute', .20), ('continue', .25), ('abstain', .20)]
def make(pool_held):
    ns = rnd.choice([2, 2, 3, 3, 4]); items = []; seen = set()
    for _ in range(ns):
        i, r = pick(pool_held)
        if r is None or i in seen: return None
        seen.add(i); items.append((i, r, window(r)))
    g = rnd.randrange(ns); gw = items[g][2]
    joined = [' '.join(w) for _, _, w in items]
    x = rnd.random(); task = None; acc = 0
    for t, p in TASKS:
        acc += p
        if x < acc: task = t; break
    L = rnd.randint(14, 32)
    if len(gw) < 12: return None
    b = rnd.randint(0, max(0, len(gw) - L)); span = gw[b:b + L]
    if len(span) < 10: return None
    if NOQ and re.search('[«»]', ' '.join(span)): return None   # نص يحوي علامات اقتباس يلتبس بغلاف الجواب «…»
    if task == 'locate':
        k = rnd.randint(4, 7); ka = rnd.randint(0, len(span) - k); key = ' '.join(span[ka:ka + k])
        if count(key, joined) != 1: return None
        q = 'أين ورد قولهم: «%s»؟' % key; ans = '«%s» — [%d]' % (' '.join(span), g + 1)
    elif task == 'attribute':
        key = ' '.join(span[:min(len(span), 18)])
        if count(key, joined) != 1: return None
        q = 'في أي المصادر ورد: «%s»؟' % key; ans = 'في [%d].' % (g + 1)
    elif task == 'continue':
        head = ' '.join(span[:10]); tail = span[10:10 + rnd.randint(8, 22)]
        if len(tail) < 6 or count(head, joined) != 1: return None
        q = 'أكمل النص من المصادر: %s' % head; ans = '%s — [%d]' % (' '.join(tail), g + 1)
    else:
        e = None
        for _ in range(10):
            j2, e = pick(pool_held)
            if e is not None and j2 not in seen: break
        if e is None or j2 in seen: return None
        k = rnd.randint(4, 7); ea = rnd.randint(0, max(0, len(e['words']) - k)); ek = e['words'][ea:ea + k]
        if len(ek) < 4: return None
        if rnd.random() < 0.3: ek = ek[:3] + [str(rnd.randint(1000, 9999))]
        key = ' '.join(ek)
        if count(key, joined) != 0: return None
        q = 'أين ورد قولهم: «%s»؟' % key; ans = ABSTAIN
    prompt = render([(short(r['title']), ' '.join(w)) for _, r, w in items], q)
    return dict(task=task, shard=shard, text=prompt + ans)
def many(pool_held, k):
    rows = []; tries = 0
    while len(rows) < k and tries < 8 * k + 100:
        tries += 1; x = make(pool_held)
        if x: rows.append(x)
    return rows
rows = many(False, n); hrows = many(True, max(50, n // 25))
rnd.shuffle(rows)
with open(out, 'w', encoding='utf8') as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
if hold_out:
    with open(hold_out, 'w', encoding='utf8') as f:
        for r in hrows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
print(shard, 'rows', len(rows), 'held', len(hrows), {t: sum(1 for r in rows if r['task'] == t) for t, _ in TASKS})
