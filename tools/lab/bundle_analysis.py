# يقيس جودة full_bundle_plain: شواهد المصحف مقابل نصه الحرفي، المعاجم، فهرس الشاملة وتغطية مكتبتنا. أرقام لا انطباعات.
import os, re, sys, json, subprocess, shutil, collections, statistics
from huggingface_hub import hf_hub_download
tok = os.environ.get('HF_TOKEN')
p = hf_hub_download('kaledgmal/nawa-data', 'full_bundle_plain.rar', repo_type='dataset', token=tok)
out = '/tmp/bundle'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
subprocess.run(['7z', 'x', '-y', '-o' + out, p], capture_output=True)
B = out + '/full_bundle_plain/'
DIA = re.compile(r'[ؐ-ًؚ-ٰٟۖ-ۭ࣓-ࣿ]')
def norm(s):
    s = DIA.sub('', s); s = re.sub(r'[أإآٱ]', 'ا', s).replace('ى', 'ي').replace('ـ', '')
    return re.sub(r'[^ء-ي]', '', s)
print('== المصحف ==')
Q = json.load(open(os.path.join(os.path.dirname(__file__), 'quran_ref.json'), encoding='utf-8'))
S = 'الفاتحة البقرة آل عمران النساء المائدة الأنعام الأعراف الأنفال التوبة يونس هود يوسف الرعد إبراهيم الحجر النحل الإسراء الكهف مريم طه الأنبياء الحج المؤمنون النور الفرقان الشعراء النمل القصص العنكبوت الروم لقمان السجدة الأحزاب سبأ فاطر يس الصافات ص الزمر غافر فصلت الشورى الزخرف الدخان الجاثية الأحقاف محمد الفتح الحجرات ق الذاريات الطور النجم القمر الرحمن الواقعة الحديد المجادلة الحشر الممتحنة الصف الجمعة المنافقون التغابن الطلاق التحريم الملك القلم الحاقة المعارج نوح الجن المزمل المدثر القيامة الإنسان المرسلات النبأ النازعات عبس التكوير الانفطار المطففين الانشقاق البروج الطارق الأعلى الغاشية الفجر البلد الشمس الليل الضحى الشرح التين العلق القدر البينة الزلزلة العاديات القارعة التكاثر العصر الهمزة الفيل قريش الماعون الكوثر الكافرون النصر المسد الإخلاص الفلق الناس'
names = ['آل عمران'] ; toks = S.split(' ')
# إعادة بناء الأسماء: «آل عمران» اسم من كلمتين
sn = []; i = 0
while i < len(toks):
    if toks[i] == 'آل': sn.append('آل عمران'); i += 2
    else: sn.append(toks[i]); i += 1
print('أسماء السور', len(sn))
vmap = {(s, a): norm(t) for s, a, t in Q}
sidx = {norm(n): k + 1 for k, n in enumerate(sn)}
sh = json.load(open(B + 'shawahid_bank.json', encoding='utf-8'))
kc = collections.Counter(); nitems = collections.Counter()
for r, v in sh.items():
    for k, arr in v.items():
        kc[k] += 1; nitems[k] += len(arr) if isinstance(arr, list) else 0
print('جذور', len(sh), 'مفاتيح', dict(kc), 'عناصر', dict(nitems))
ok = bad = unp = trunc = 0; badx = []
for r, v in sh.items():
    for t in v.get('q', []):
        m = re.search(r'\[([^\]:]+):(\d+)\]\s*$', t)
        if not m: unp += 1; continue
        sno = sidx.get(norm(m.group(1))); a = int(m.group(2)); txt = t[:m.start()].strip()
        if txt.endswith('…'): trunc += 1; txt = txt[:-1]
        if not sno or (sno, a) not in vmap: unp += 1; continue
        if norm(txt) and norm(txt) in vmap[(sno, a)]: ok += 1
        else: bad += 1; badx.append((r, t[:120]))
print('آيات: مطابقة', ok, 'غير مطابقة', bad, 'غير مفهومة', unp, 'مبتورة بـ…', trunc)
for x in badx[:8]: print('  غير مطابقة:', x)
for k in kc:
    if k != 'q':
        e = next((v[k][0] for v in sh.values() if v.get(k)), None); print('عيّنة', k, ':', str(e)[:300])
print('\n== المعاجم ==')
js = open(B + 'lexicon_harvest.js', encoding='utf-8').read()
for l in js.split('\n'):
    if re.search(r"['\"](تج|لس|قم)['\"]", l): print('  ', l.strip()[:200]); 
srcs = collections.Counter(); ln = collections.defaultdict(list); dia = collections.defaultdict(list); per = collections.Counter(); n = 0
with open(B + 'lexicon_roots.jsonl', encoding='utf-8') as f:
    for l in f:
        o = json.loads(l); n += 1; per[len(o['texts'])] += 1
        for s, t in o['texts'].items():
            srcs[s] += 1; ln[s].append(len(t)); dia[s].append(len(DIA.findall(t)) / max(1, len(re.findall(r'[ء-ي]', t))))
print('جذور', n, 'عدد المصادر لكل جذر', dict(sorted(per.items())))
for s, c in srcs.most_common():
    print('  ', s, 'جذور', c, 'متوسط الطول', int(statistics.mean(ln[s])), 'حركات/حرف', round(statistics.mean(dia[s]), 2))
rt = [json.loads(l)['r'] for l in open(B + 'lexicon_roots.jsonl', encoding='utf-8')]
print('أطوال الجذور', dict(collections.Counter(len(r) for r in rt)), 'مكرر', len(rt) - len(set(rt)))
print('\n== الفهرس ==')
rows = [l.rstrip('\n').split('\t') for l in open(B + 'catalog.tsv', encoding='utf-8')]
print('صفوف', len(rows), 'أعمدة', collections.Counter(len(r) for r in rows))
cat = collections.Counter(r[3] for r in rows if len(r) > 3); print('تصنيفات', len(cat)); 
for c, k in cat.most_common(30): print('  ', k, c)
ids = {r[0] for r in rows}
have = set()
for nm in ['fiqh', 'hadith', 'lugha', 'rijal', 'tafsir']:
    fp = hf_hub_download('kaledgmal/nawa-corpus', f'books_{nm}.json', repo_type='dataset', token=tok)
    bk = json.load(open(fp, encoding='utf-8')); us = [b['uri'] for b in bk]
    sid = {m.group(1).lstrip('0') for u in us for m in [re.search(r'Shamela0*(\d+)', u)] if m}
    print(nm, 'كتب', len(bk), 'بمعرّف شاملة', len(sid), 'منها في الفهرس', len(sid & {i.lstrip('0') for i in ids}))
    have |= sid
print('مكتبتنا من الشاملة', len(have), 'من', len(ids))
print('\n== ind_1 ==')
w = open(B + 'ind_1.txt', encoding='utf-8').read().split('\n'); print('كلمات', len(w), 'فريدة', len(set(w)), 'عيّنة وسط', w[len(w) // 2:len(w) // 2 + 8])
