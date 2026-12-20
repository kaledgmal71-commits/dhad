# يبحث عن كتاب من الشاملة (BOOK_ID) في بيانات Shamela4_Full_DB: تصنيفه ومساره وصفحاته، وهل هو في مكتبة نواة الحالية.
import os, sys, json, subprocess, re
subprocess.run([sys.executable, '-m', 'pip', '-q', 'install', 'pyarrow'], check=False)
import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download, HfApi
BID = os.environ.get('BOOK_ID', '16953'); T = os.environ.get('HF_TOKEN')
p = hf_hub_download('AuthenticIlm/Shamela4_Full_DB', '_meta/book_metadata.parquet', repo_type='dataset', token=T)
t = pq.read_table(p); print('أعمدة:', t.column_names, 'صفوف:', t.num_rows, flush=True)
rows = t.to_pylist()
hit = [r for r in rows if str(r.get('book_id')) == BID or 'المسند المصنف المعلل' in str(r.get('title_ar') or r.get('title') or '')]
for r in hit: print(json.dumps({k: (str(v)[:120]) for k, v in r.items()}, ensure_ascii=False))
a = HfApi(token=T)
for r in hit:
    key = str(r.get('book_id'))
    fs = [f for f in a.list_repo_files('AuthenticIlm/Shamela4_Full_DB', repo_type='dataset') if re.search(r'(^|/)%s(/|_|\.)' % key, f) or ('/' + key + '/') in f]
    print('ملفات الكتاب', key, len(fs), fs[:6], flush=True)
print('--- هل في مكتبة نواة الحالية؟')
for s in ('fiqh', 'hadith', 'tafsir', 'rijal', 'lugha'):
    try:
        b = json.load(open(hf_hub_download('kaledgmal/nawa-corpus', 'books_%s.json' % s, repo_type='dataset', token=T), encoding='utf8'))
    except Exception as e: print(s, 'خطأ', repr(e)[:80]); continue
    m = [x for x in b if 'المسند المصنف المعلل' in x.get('title', '') or 'Shamela0016953' in x.get('uri', '')]
    print(s, len(b), 'كتابًا؛ مطابق:', len(m), [x['uri'] for x in m][:3])
