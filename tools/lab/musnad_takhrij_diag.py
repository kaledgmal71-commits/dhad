# تشخيص: لماذا لا يخرج من المسند إلا ٢٤٣٠ مثال حكم وعلّة مع نحو ١١ ألف «فوائد»؟ (بلا رفع)
import os, sys, json, gzip, collections, re
sys.path.insert(0, 'tools/lm')
from huggingface_hub import hf_hub_download
import takhrij_build as B
pg = hf_hub_download('kaledgmal/nawa-books-private', 'shamela4/musnad_musannaf_mualal_5251.pages.jsonl.gz', repo_type='dataset', token=os.environ.get('HF_TOKEN'))
pages = [json.loads(l) for l in gzip.open(pg, 'rt', encoding='utf8') if l.strip()]
c = collections.Counter(); sl = []; fl = []
for num, body in B.entries(pages):
    c['entries'] += 1; stem, routes, fw = B.parse(body); sw = len(stem.split()); fwn = len(fw.split())
    if '- فوائد:' in body: c['has_fawaid'] += 1
    else: continue
    sl.append(sw); fl.append(fwn)
    if sw < 8: c['stem<8'] += 1
    elif sw > B.STEM_W: c['stem>%d' % B.STEM_W] += 1
    elif fwn < 12: c['fw<12'] += 1
    elif 'الحديث رقم' in fw: c['xref'] += 1
    else: c['ok'] += 1
print(dict(c), flush=True)
sl.sort(); fl.sort(); q = lambda a, p: a[int(len(a) * p)]
print('طول المتن بالكلمات ع٢٥/٥٠/٧٥/٩٠:', [q(sl, p) for p in (.25, .5, .75, .9)], '| طول الفوائد:', [q(fl, p) for p in (.25, .5, .75, .9)], flush=True)
