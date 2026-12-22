# يقيس مواضع الاعتراض والجواب الصريحة («فإن قيل … قلنا/فالجواب …») وسلاسل التعليل في عيّنات الشاملة، ويعرض نماذج حقيقية. قراءة فقط.
import os, re, json, random, hashlib, collections
from huggingface_hub import hf_hub_download, HfApi
sys_path = __import__('sys').path; sys_path.insert(0, 'tools/lm')
import discourse_build as D
T = os.environ.get('HF_TOKEN'); DS = 'AuthenticIlm/Shamela4_Full_DB'; a = HfApi(token=T)
CATS = ['11__أصول-الفقه', '12__علوم-الفقه-والقواعد-الفقهية', '13__المنطق', '19__مسائل-فقهية', '18__الفقه-العام', '04__علوم-القرآن-وأصول-التفسير', '10__علوم-الحديث', '01__العقيدة']
OBJ = re.compile(r'(?:فإن قيل|فإن قلت|فإن قال قائل|فإن اعترض|ولقائل أن يقول|فإن قيل:?)\s*[:،]?\s*([^.؟]{15,350}[.؟])\s*(?:قلنا|قلت|فالجواب|والجواب|فنقول|فيقال|قيل)\s*[:،]?\s*([^.؟]{15,400}[.؟])')
for cat in CATS:
    books = sorted({f.path.split('/')[1] for f in a.list_repo_tree(DS, path_in_repo=cat, repo_type='dataset') if hasattr(f, 'path') and '/' in f.path})
    random.seed(hashlib.md5(cat.encode()).hexdigest()); pick = random.sample(books, min(25, len(books))); n = 0; chars = 0; ex = []
    for b in pick:
        try: p = hf_hub_download(DS, cat + '/' + b + '/pages.jsonl', repo_type='dataset', token=T)
        except Exception: continue
        pages = [json.loads(l) for l in open(p, encoding='utf8') if l.strip()]
        for s in range(0, max(1, len(pages) - 9), 10):
            t = D.clean(' '.join(x.get('body') or '' for x in pages[s:s + 10])); chars += len(t)
            for m in OBJ.finditer(t):
                n += 1
                if len(ex) < 2 and random.random() < .15: ex.append((D.title_of(b)[:40], m.group(1)[:200], m.group(2)[:220]))
    print('\n=== %s | كتب %d | حروف %d | مواضع اعتراض/جواب %d | لكل مليون حرف %.1f' % (cat, len(pick), chars, n, n * 1e6 / max(chars, 1)), flush=True)
    for b, q, an in ex: print('   [%s] اعتراض: %s || جواب: %s' % (b, q, an), flush=True)
