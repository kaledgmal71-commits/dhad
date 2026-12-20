# يستكشف بنية المسند المصنف المعلل (من المستودع الخاص): ترقيم الأحاديث، وأقسام كل حديث (الطرق، الفوائد، الحكم)، لبناء أمثلة تخريج.
import os, json, gzip, re, collections
from huggingface_hub import hf_hub_download
T = os.environ.get('HF_TOKEN')
pg = hf_hub_download('kaledgmal/nawa-books-private', 'shamela4/musnad_musannaf_mualal_5251.pages.jsonl.gz', repo_type='dataset', token=T)
pages = [json.loads(l) for l in gzip.open(pg, 'rt', encoding='utf8') if l.strip()]
tx = ''; 
for p in pages: tx += (p.get('body') or '') + '\n'
print('حروف', len(tx), flush=True)
for name, pat in [('رقم - ', r'(?m)^\s*([٠-٩]{1,5})\s*[-–]\s'), ('رقم - وسط السطر', r'(?<=[\.\n])\s*([٠-٩]{1,5})\s*-\s*(?=[^\s٠-٩])'), ('أخرجه', r'أخرجه '), ('فوائد', r'فوائد:'), ('قلنا:', r'قلنا:'), ('رقم حديث حرف ح', r'\n\s*[٠-٩]+\s*-\s*عن ')]:
    print(name, len(re.findall(pat, tx)), flush=True)
heads = [m.start() for m in re.finditer(r'(?m)^\s*([٠-٩]{1,5})\s*-\s', tx)]
print('رؤوس مرقَّمة بدء السطر:', len(heads), flush=True)
import random; random.seed(7)
for pos in (heads[len(heads) // 5], heads[len(heads) // 2], heads[4 * len(heads) // 5]) if heads else []:
    print('=' * 60); print(tx[pos:pos + 2600]); 
print('أول صفحة من الجزء الأول بعد المقدمة:'); 
for p in pages[1200:1202]: print(p.get('part'), p.get('page_num'), (p.get('body') or '')[:1500])
