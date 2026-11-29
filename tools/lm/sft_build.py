# يبني بيانات ضبط التعليمات من مكتبة نواة بلا اختلاق: كل جواب مقتطف حرفي من المصدر مع عزوه، أو امتناع حين لا مصدر.
# المهام: (١) اقتباس حرفي بالسؤال الدلالي، (٢) إكمال نص من بدايته، (٣) عزو مقطع إلى كتابه وصفحته، (٤) امتناع عند غياب الدليل.
# المدخل: ملفات الفهرس المسطّح (.cix/.chk) من مجلد، المخرج: JSONL {task, messages, source}.
import sys, os, json, struct, zlib, random, re
src, out, shard, n = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
rnd = random.Random(20261129)
cix = open(f'{src}/nawa_{shard}.cix', 'rb').read(); chk = open(f'{src}/nawa_{shard}.chk', 'rb')
N = len(cix) // 4 - 1
offs = struct.unpack('<%dI' % (N + 1), cix)
def rec(i):
    chk.seek(offs[i]); b = chk.read(offs[i + 1] - offs[i]); ml = b[0] | (b[1] << 8)
    m = b[2:2 + ml].decode('utf8').split('\x1f'); return dict(title=m[0], author=m[1], head=m[3], page=m[4], text=zlib.decompress(b[2 + ml:]).decode('utf8'))
def cite(r): return r['title'] + (' — ' + r['author'] if r['author'] else '') + ('، ' + r['page'] if r['page'] else '')
SYS = 'أجب من المصادر المعطاة فقط. انقل النص المنسوب حرفيًا مع العزو، وإن لم تجد الدليل فقل إنك لم تجده.'
rows = []
for i in rnd.sample(range(N), min(N, n)):
    r = rec(i); t = re.sub(r'\s+', ' ', r['text']).strip()
    if len(t) < 200: continue
    w = t.split(); k = rnd.randint(4, 7); a = rnd.randint(0, max(0, len(w) - 40)); key = ' '.join(w[a:a + k]); body = ' '.join(w[a:a + 60])
    kind = rnd.random()
    if kind < 0.4:
        q = 'أين ورد قولهم: «%s»؟' % key; ans = '«%s»\n— %s' % (body, cite(r))
    elif kind < 0.7:
        q = 'أكمل النص: %s' % ' '.join(w[a:a + 12]); ans = '%s\n— %s' % (' '.join(w[a + 12:a + 70]), cite(r))
    else:
        q = 'من أي كتاب هذا النص: «%s»؟' % ' '.join(w[a:a + 25]); ans = 'من %s.' % cite(r)
    rows.append(dict(task='quote' if kind < 0.4 else 'continue' if kind < 0.7 else 'attribute', source=cite(r), messages=[dict(role='system', content=SYS), dict(role='user', content=q), dict(role='assistant', content=ans)]))
for j in range(max(1, len(rows) // 10)):
    r = rec(rnd.randrange(N)); w = re.sub(r'\s+', ' ', r['text']).split()
    if len(w) < 12: continue
    junk = ' '.join(rnd.sample(w, 3)) + ' ' + str(rnd.randint(1000, 9999))
    rows.append(dict(task='abstain', source='', messages=[dict(role='system', content=SYS), dict(role='user', content='ما نص قولهم: «%s» في مصادرك؟' % junk), dict(role='assistant', content='لم أجد هذا النص في المصادر المتاحة، فلا أنسب إليها ما لم أقف عليه.')]))
rnd.shuffle(rows)
with open(out, 'w', encoding='utf8') as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
print('rows', len(rows), {t: sum(1 for r in rows if r['task'] == t) for t in ('quote', 'continue', 'attribute', 'abstain')})
