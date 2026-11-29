# يحوّل قاعدة SQLite لشظية إلى ملفات بحث مسطّحة تُقرأ من المتصفح بطلبات Range قليلة (كل استعلام ~٥ طلبات متتابعة بدل مئات).
# الملفات: .dir (رأس + جدول دلاء)، .lex (دلاء المعجم)، .pst (قوائم الورود)، .cix (إزاحات المقاطع)، .chk (المقاطع: عزو + نص مضغوط)
import sys, os, sqlite3, zlib, struct, array, time
sys.path.insert(0, os.path.dirname(__file__))
from common import tokens
src, out, shard = sys.argv[1], sys.argv[2], sys.argv[3]
CAP = int(os.environ.get('CAP', '60000'))
db = sqlite3.connect(src); books = {r[0]: r[1:] for r in db.execute('SELECT id,title,author,date FROM books')}
post = {}; offs = array.array('I'); n = 0; t0 = time.time()
chk = open(f'{out}/nawa_{shard}.chk', 'wb'); pos = 0
for cid, bk, page, head, txt in db.execute('SELECT id,book,page,head,txt FROM chunks ORDER BY id'):
    text = zlib.decompress(txt).decode('utf8'); tb = books.get(bk, ('', '', ''))
    meta = '\x1f'.join([tb[0] or '', tb[1] or '', tb[2] or '', head or '', page or '']).encode('utf8')[:65000]
    rec = struct.pack('<H', len(meta)) + meta + zlib.compress(text.encode('utf8'), 6)
    offs.append(pos); chk.write(rec); pos += len(rec)
    for t in set(tokens(text)):
        a = post.get(t)
        if a is None: a = post[t] = array.array('I')
        a.append(n)
    n += 1
    if n % 50000 == 0: print(shard, n, int(time.time() - t0), 's', flush=True)
offs.append(pos); chk.close()
with open(f'{out}/nawa_{shard}.cix', 'wb') as f: f.write(offs.tobytes() if sys.byteorder == 'little' else b''.join(struct.pack('<I', x) for x in offs))
def fnv(b):
    h = 2166136261
    for x in b: h = ((h ^ x) * 16777619) & 0xFFFFFFFF
    return h
nt = len(post); B = 1
while B * 6 < nt: B <<= 1
buckets = [[] for _ in range(B)]
pst = open(f'{out}/nawa_{shard}.pst', 'wb'); pp = 0
def venc(ids):
    o = bytearray(); prev = 0
    for x in ids:
        d = x - prev; prev = x
        while d >= 128: o.append((d & 127) | 128); d >>= 7
        o.append(d)
    return bytes(o)
for t, ids in post.items():
    tb = t.encode('utf8')
    if len(tb) > 255: continue
    df = len(ids)
    if df > CAP: off = ln = 0
    else:
        b = venc(ids); off = pp; ln = len(b); pst.write(b); pp += ln
    buckets[fnv(tb) & (B - 1)].append(struct.pack('<B', len(tb)) + tb + struct.pack('<III', off, ln, df))
pst.close()
lex = open(f'{out}/nawa_{shard}.lex', 'wb'); dr = array.array('I'); lp = 0
for bk in buckets:
    dr.append(lp); d = b''.join(bk); lex.write(d); lp += len(d)
dr.append(lp); lex.close()
with open(f'{out}/nawa_{shard}.dir', 'wb') as f:
    f.write(struct.pack('<IIII', 0x4E415731, B, n, nt)); f.write(dr.tobytes())
for e in ('chk', 'cix', 'pst', 'lex', 'dir'): print(e, os.path.getsize(f'{out}/nawa_{shard}.{e}') // 1000, 'KB')
print('DONE', shard, 'chunks', n, 'tokens', nt, 'B', B, int(time.time() - t0), 's')
