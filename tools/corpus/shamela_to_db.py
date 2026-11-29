# يحوّل كتب الشاملة (Shamela4: pages.jsonl) إلى قاعدة بنفس مخطط شظايا المكتبة (books, chunks) ليُحوَّل بعدها إلى فهرس مسطّح.
# الكتب المخفية (is_hidden) تُستبعد.
import sys, os, json, glob, sqlite3, zlib, re
root, out = sys.argv[1], sys.argv[2]
db = sqlite3.connect(out)
db.executescript('CREATE TABLE books(id INTEGER PRIMARY KEY, uri TEXT, title TEXT, author TEXT, date TEXT, tags TEXT); CREATE TABLE chunks(id INTEGER PRIMARY KEY, book INTEGER, page TEXT, head TEXT, txt BLOB);')
cid = 0; nb = 0; skipped = 0
def split(t):
    t = re.sub(r'\s+', ' ', t).strip(); o = []
    while len(t) > 1100:
        k = t.rfind(' ', 600, 1100); k = k if k > 0 else 1100
        o.append(t[:k]); t = t[k:].strip()
    if t: o.append(t)
    return o
for pf in sorted(glob.glob(os.path.join(root, '**', 'pages.jsonl'), recursive=True)):
    mp = os.path.join(os.path.dirname(pf), 'book_metadata.json')
    if not os.path.exists(mp): continue
    m = json.load(open(mp, encoding='utf8'))
    if m.get('is_hidden'): skipped += 1; continue
    nb += 1; bid = nb
    db.execute('INSERT INTO books VALUES(?,?,?,?,?,?)', (bid, str(m.get('book_id')), m.get('title_ar') or '', m.get('main_author_name_ar') or '', '', 'shamela'))
    acc = ''; accp = ''
    def flush():
        global cid, acc
        if len(acc) >= 40:
            cid += 1; db.execute('INSERT INTO chunks VALUES(?,?,?,?,?)', (cid, bid, accp, '', zlib.compress(acc.strip().encode('utf8'), 6)))
        acc = ''
    for line in open(pf, encoding='utf8'):
        if not line.strip(): continue
        try: p = json.loads(line)
        except Exception: continue
        body = p.get('body')
        if not isinstance(body, str): continue
        lab = ('ج%s ' % p.get('part') if p.get('part') not in (None, '') else '') + ('ص%s' % p.get('page_num') if p.get('page_num') not in (None, '') else '')
        for piece in split(body):
            if not acc: accp = lab
            acc += ' ' + piece
            if len(acc) >= 600: flush()
        if acc and len(acc) >= 400: flush()
    flush()
    if nb % 10 == 0: db.commit()
db.commit(); print('books', nb, 'hidden skipped', skipped, 'chunks', cid)
