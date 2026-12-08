import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gaps as G
fail = []
def check(c, m):
    if not c: fail.append(m); print('✗', m)
T = '## هـ\n| البند | الحالة |\n|---|---|\n| هـ٤ ضغط السياق | ⬜ |\n| ب٥ الضبط الموجَّه SFT | ⬜ |\n| ش٩ بيانات | ⬜ ينتظر موافقة |\n| د١ محلّل | ✅ |\n'
it = G.parse(T); check([i['lane'] for i in it] == ['engine', 'gpu', 'claude'], 'مسارات الفجوات')
a = G.refresh([]) if False else None
import tempfile
prev = [dict(i, id='G007', done=True, note='x') for i in it[:1]]
G.INV = tempfile.mktemp(); open(G.INV, 'w', encoding='utf8').write(T); r = G.refresh(prev)
check(r[0]['id'] == 'G007' and r[0]['done'] and r[1]['id'] == 'G008', 'يحفظ الحالة والمعرّفات عند إعادة التوليد')
check(G.next_per_lane(r)['gpu']['title'].startswith('ب٥') and 'engine' not in G.next_per_lane(r), 'التالي لكل مسار يتخطى المنجَز')
print('نجح' if not fail else 'فشل %d' % len(fail)); sys.exit(1 if fail else 0)
