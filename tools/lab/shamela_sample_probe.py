# مسبار عيّنات: من كل تصنيف مستهدف يأخذ عيّنة كتب وصفحات (دون حفظها) ويقيس شيوع علامات الترجيح والسؤال والجواب والتعليل
# ويطبع مقاطع حول علامة الترجيح لأرى بنية الخطاب الفعلية قبل تصميم مهام «مقدمات ← نتائج ← ترجيح». قراءة فقط.
import os, re, json, random, hashlib, collections
from huggingface_hub import hf_hub_download, HfApi
T = os.environ.get('HF_TOKEN'); D = 'AuthenticIlm/Shamela4_Full_DB'; a = HfApi(token=T)
CATS = ['11__أصول-الفقه', '12__علوم-الفقه-والقواعد-الفقهية', '22__الفتاوى', '20__السياسة-الشرعية-والقضاء', '13__المنطق', '09__العلل-والسؤلات-الحديثية']
K = int(os.environ.get('BOOKS', 10)); PG = int(os.environ.get('PAGES', 30))
M = {'ترجيح': r'(?:والراجح|والأرجح|والصحيح|والأظهر|والأقرب|والمختار|والصواب|والأصح|الراجح)', 'سؤال': r'(?:سُئل|سئل|وسئل|مسألة\s*:|س\s*:|السؤال)', 'جواب': r'(?:فأجاب|أجاب|الجواب|فأجاب بقوله|ج\s*:)',
     'تعليل': r'(?:لأن|لأنه|لأنها|ولهذا|ولذلك|فإنه|فإن\s)', 'خلاف': r'(?:واختلف|اختلفوا|وقيل|قولان|وجهان|روايتان|والثاني|والأول)', 'عزو': r'(?:رواه|أخرجه|قاله|ذكره|نقله|حكاه)', 'استدلال': r'(?:واستدل|ودليله|دليله|احتج|حجته|يدل على)'}
for cat in CATS:
    books = sorted({f.path.split('/')[1] for f in a.list_repo_tree(D, path_in_repo=cat, repo_type='dataset') if hasattr(f, 'path') and '/' in f.path})
    random.seed(hashlib.md5(cat.encode()).hexdigest()); pick = random.sample(books, min(K, len(books)))
    cnt = collections.Counter(); chars = 0; npages = 0; snips = []
    for b in pick:
        try: p = hf_hub_download(D, cat + '/' + b + '/pages.jsonl', repo_type='dataset', token=T)
        except Exception as e: print('تعذّر', b, str(e)[:60]); continue
        pages = [json.loads(l) for l in open(p, encoding='utf8') if l.strip()]
        for pg in random.sample(pages, min(PG, len(pages))):
            t = pg.get('body') or ''; chars += len(t); npages += 1
            for k, rx in M.items(): cnt[k] += len(re.findall(rx, t))
            m = re.search(M['ترجيح'], t)
            if m and len(snips) < 3 and len(t) > 400: s = max(0, m.start() - 330); snips.append((b[:40], pg.get('page_num'), re.sub(r'\s+', ' ', t[s:m.start() + 220])))
    print('\n=== %s | كتب مأخوذة %d من %d | صفحات %d | حروف %d' % (cat, len(pick), len(books), npages, chars), flush=True)
    print('   كل ١٠٠٠ حرف: ' + ' | '.join('%s %.2f' % (k, cnt[k] * 1000 / max(chars, 1)) for k in M), flush=True)
    for b, n, s in snips: print('   [%s ص%s] ...%s' % (b, n, s), flush=True)
