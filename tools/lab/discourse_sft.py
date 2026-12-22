# يبني أمثلة الخطاب (فتوى/ترجيح) بالعيّنات: من كل تصنيف مستهدف عيّنة كتب، ومن كل كتاب نوافذ صفحات متتالية تُمسح ولا يُحفظ منها إلا المثال؛
# المحجوز كتب كاملة (crc32 لمعرّف الكتاب) لقياس التعميم على كتب لم تُرَ. يرفع إلى المستودع الخاص فقط.
import os, sys, re, json, random, zlib, collections
from huggingface_hub import hf_hub_download, HfApi
sys.path.insert(0, 'tools/lm')
import discourse_build as D
T = os.environ.get('HF_TOKEN'); R = 'kaledgmal/nawa-books-private'; DS = 'AuthenticIlm/Shamela4_Full_DB'; a = HfApi(token=T)
if not a.dataset_info(R).private: print('المستودع عام؛ لا عمل'); sys.exit(3)
CATS = ['11__أصول-الفقه', '12__علوم-الفقه-والقواعد-الفقهية', '22__الفتاوى', '20__السياسة-الشرعية-والقضاء', '09__العلل-والسؤلات-الحديثية', '10__علوم-الحديث', '19__مسائل-فقهية', '18__الفقه-العام', '13__المنطق', '01__العقيدة', '04__علوم-القرآن-وأصول-التفسير']
KC = {'11': 120, '12': 58, '22': 65, '20': 60, '09': 78, '10': 80, '19': 120, '18': 80, '13': 11, '01': 100, '04': 80}; WIN = int(os.environ.get('WIN', 10)); CAP = int(os.environ.get('CAP', 300))
random.seed(7); train, held = [], []; stat = collections.Counter()
for cat in CATS:
    books = sorted({f.path.split('/')[1] for f in a.list_repo_tree(DS, path_in_repo=cat, repo_type='dataset') if hasattr(f, 'path') and '/' in f.path})
    for b in random.sample(books, min(KC[cat[:2]], len(books))):
        try: p = hf_hub_download(DS, cat + '/' + b + '/pages.jsonl', repo_type='dataset', token=T)
        except Exception as e: print('تعذّر', b, str(e)[:50], flush=True); continue
        pages = [json.loads(l) for l in open(p, encoding='utf8') if l.strip()]
        if len(pages) < WIN: continue
        starts = range(0, len(pages) - WIN + 1, WIN); got = []
        for s in starts:
            win = pages[s:s + WIN]; got += list(D.rows(' '.join(x.get('body') or '' for x in win), b))
        random.shuffle(got); got = got[:CAP]; dst = held if zlib.crc32(b.split('__')[0].encode()) % 10 == 0 else train
        for r in got: r['shard'] = 'discourse'; dst.append(r); stat[(cat[:2], r['task'], dst is held)] += 1
for k in sorted(stat): print(k, stat[k], flush=True)
for name, rows in (('discourse_sft.jsonl', train), ('discourse_sft_held.jsonl', held)):
    L = sorted(len(x['text'].split()) for x in rows) or [0]; print(name, 'أمثلة', len(rows), '| كلمات: وسيط', L[len(L) // 2], 'أقصى', L[-1], flush=True)
    os.makedirs('/tmp/d', exist_ok=True)
    with open('/tmp/d/' + name, 'w', encoding='utf8') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    a.upload_file(path_or_fileobj='/tmp/d/' + name, path_in_repo='discourse/' + name, repo_id=R, repo_type='dataset'); print('رُفع', name, flush=True)
for t in ('fatwa', 'tarjih', 'ijaba'):
    x = next((x for x in train if x['task'] == t), None)
    if x: print('--- عيّنة', t); print(x['text'][:1100], flush=True)
