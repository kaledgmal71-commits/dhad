# يبني قاعدة SQLite لجزء من المكتبة: مقاطع نصية مضغوطة + فهرس FTS5 بلا محتوى على نص مطبَّع. الاستعمال: python3 build_shard.py R_DIR OUT_DIR SHARD
import sys, os, re, json, sqlite3, zlib, time
sys.path.insert(0, os.path.dirname(__file__))
from common import tokens
R, OUT, SHARD = sys.argv[1:4]
books = json.load(open(OUT + '/books.json', encoding='utf8'))
db = sqlite3.connect(f'{OUT}/nawa_{SHARD}.db'); c = db.cursor()
c.executescript('''PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
CREATE TABLE books(id INTEGER PRIMARY KEY, uri TEXT, title TEXT, author TEXT, date TEXT, tags TEXT);
CREATE TABLE chunks(id INTEGER PRIMARY KEY, book INTEGER, page TEXT, head TEXT, txt BLOB);
CREATE VIRTUAL TABLE f USING fts5(t, content='', tokenize='unicode61', detail=none);''')
PG = re.compile(r'PageV(\d+)P(\d+)'); JUNK = re.compile(r'ms\d+|Milestone\d+|PageV\d+P\d+|%~%|\bPage\w*\b')
def paras(path):
    started = False; cur = []; head = ''; page = ''
    for ln in open(path, encoding='utf8', errors='ignore'):
        ln = ln.rstrip('\n')
        if not started:
            if ln.startswith('#META#Header#End#'): started = True
            continue
        if ln.startswith('#META#'): continue
        m = PG.search(ln)
        if ln.startswith('### '):
            if cur: yield ' '.join(cur), head, page; cur = []
            head = re.sub(r'^###\s*[|\s]*', '', ln).strip()[:120]; continue
        if ln.startswith('# ') or ln.startswith('$') or not ln.strip():
            if cur: yield ' '.join(cur), head, page; cur = []
        body = JUNK.sub(' ', re.sub(r'^(#|~~|\$+)\s*', '', ln)).strip()
        if m: page = f'ج{int(m.group(1))} ص{int(m.group(2))}'
        if body: cur.append(body)
    if cur: yield ' '.join(cur), head, page
def split(txt, lim=1100):
    if len(txt) <= lim * 1.4: yield txt; return
    w = txt.split(' '); buf = []; n = 0
    for x in w:
        buf.append(x); n += len(x) + 1
        if n >= lim: yield ' '.join(buf); buf = []; n = 0
    if buf: yield ' '.join(buf)
cid = 0; t0 = time.time(); nb = 0
for bi, b in enumerate(books, 1):
    d = os.path.join(R, b['path'])
    if not os.path.isfile(d): continue
    c.execute('INSERT INTO books VALUES(?,?,?,?,?,?)', (bi, b['uri'], b['title'], b['author'], b['date'], b['tags'])); nb += 1
    acc = []; accn = 0; hh = ''; pp = ''
    def flush():
        global cid, acc, accn
        if not acc: return
        txt = ' '.join(acc); acc = []; accn = 0
        if len(txt) < 40: return
        tk = tokens(txt)
        if len(tk) < 5: return
        cid += 1
        c.execute('INSERT INTO chunks VALUES(?,?,?,?,?)', (cid, bi, pp, hh, zlib.compress(txt.encode('utf8'), 6)))
        c.execute('INSERT INTO f(rowid,t) VALUES(?,?)', (cid, ' '.join(tk)))
    for para, head, page in paras(d):
        for piece in split(para):
            if head != hh and acc: flush()
            hh = head; pp = page or pp; acc.append(piece); accn += len(piece)
            if accn >= 600: flush()
    flush()
    if bi % 50 == 0: db.commit(); print(SHARD, bi, '/', len(books), 'chunks', cid, int(time.time() - t0), 's', flush=True)
db.commit(); c.execute("INSERT INTO f(f) VALUES('optimize')"); db.commit()
print('DONE', SHARD, 'books', nb, 'chunks', cid, 'size MB', os.path.getsize(f'{OUT}/nawa_{SHARD}.db') // 10**6)
