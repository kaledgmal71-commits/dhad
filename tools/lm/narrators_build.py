# يبني أمثلة «حال الراوي» و«أقوال النقاد فيه» من narrators.jsonl (Shamela4_Full_DB/_meta): نص حرفي من الكتب بمصدره، بلا سياق مسترجَع.
# الاستعمال: python3 narrators_build.py narrators.jsonl out.jsonl held.jsonl
import sys, json, re, zlib, collections
sys.path.insert(0, __file__.rsplit('/', 1)[0] if '/' in __file__ else '.')
from sft_data import QTAG, ATAG
ZW = '\u200c\u200d\u200e\u200f'
WORDS_MAX = 230
def clean(s): return re.sub(r'\s+', ' ', (s or '').strip(ZW + ' ').replace('\u200c', '')).strip()
def j(s):
    try: return json.loads(s) if s else None
    except Exception: return None
def summary(rec):
    b = j(rec.get('biography_text')) or {}
    return {clean(k): clean(v) for k, v in (b.get('summary') or []) if isinstance(k, str) and isinstance(v, str)}
def statements(rec):
    c = j(rec.get('criticism_text')) or {}
    out = []
    for key, v in c.items():
        if not isinstance(v, list): continue
        for it in v:
            try: critic, sts = it
            except Exception: continue
            good = [(clean(s[0]), clean(s[1])) for s in sts if isinstance(s, list) and len(s) >= 2 and isinstance(s[0], str) and isinstance(s[1], str)
                    and '«' not in s[0] and '»' not in s[0] and '«' not in s[1] and len(s[0].split()) >= 3 and len(s[0].split()) <= 45]
            if good: out.append((clean(critic), good))
    return out
def hukm(s):
    parts = []
    if s.get('طبقة رواة التقريب'): parts.append('طبقته في التقريب: ' + s['طبقة رواة التقريب'] + '.')
    if s.get('الرتبة عند ابن حجر'): parts.append('رتبته عند ابن حجر: ' + s['الرتبة عند ابن حجر'] + '.')
    if s.get('تاريخ الوفاة'): parts.append('وفاته: ' + s['تاريخ الوفاة'] + '.')
    return ' '.join(parts) if s.get('الرتبة عند ابن حجر') else ''
def jarh(sts):
    lines = []
    for critic, good in sts:
        txt, src = min(good, key=lambda g: len(g[0]))
        lines.append('- ' + txt + ' «' + src + '»')
        if len(lines) == 4: break
    if len(lines) < 2: return ''
    a = '\n'.join(lines); w = a.split()
    return a if len(w) <= WORDS_MAX else ''
def rows(recs):
    names = collections.Counter(clean(r.get('long_name')) for r in recs)
    for r in recs:
        name = clean(r.get('long_name'))
        if not name or names[name] > 1 or len(name.split()) > 25: continue
        s = summary(r); key = str(r.get('id'))
        h = hukm(s)
        if h: yield key, dict(task='rawi_hukm', shard='narrators', text=QTAG + '\nما حال الراوي ' + name + '؟\n' + ATAG + '\n' + h)
        a = jarh(statements(r))
        if a: yield key, dict(task='rawi_jarh', shard='narrators', text=QTAG + '\nما أقوال النقاد في الراوي ' + name + '؟\n' + ATAG + '\n' + a)
if __name__ == '__main__':
    src, out, hold = sys.argv[1:4]
    recs = [json.loads(l) for l in open(src, encoding='utf-8') if l.strip()]
    cnt = collections.Counter()
    with open(out, 'w', encoding='utf-8') as fo, open(hold, 'w', encoding='utf-8') as fh:
        for key, r in rows(recs):
            held = zlib.crc32(key.encode()) % 50 == 0
            (fh if held else fo).write(json.dumps(r, ensure_ascii=False) + '\n'); cnt[(r['task'], held)] += 1
    print('سجلات', len(recs), dict(cnt))
