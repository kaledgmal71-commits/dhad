# يبني أمثلة المعاجم: «ما ورد في «المعجم» في مادة (الجذر)؟» ← نص المادة حرفيًا من ذلك المعجم (حتى ١٨٠ كلمة).
# الأسماء لا تُنسب إلا للرموز التي تحقّقتُ من نصوصها؛ الرموز الملتبسة (أص، مح، جم، غح) تُترك. المحجوز بحسب الجذر (crc32) لقياس التعميم.
# يرفع إلى المستودع الخاص فقط (lexicon/). LEX_FILE يعطّل الاستخراج والرفع للاختبار المحلي.
import os, sys, re, json, random, zlib, collections, shutil, subprocess
sys.path.insert(0, 'tools/lm')
QTAG, ATAG = '<|سؤال|>', '<|جواب|>'
try:
    import discourse_build as D; QTAG, ATAG = D.QTAG, D.ATAG
except Exception: pass
NAMES = {'تج': 'تاج العروس', 'لس': 'لسان العرب', 'مق': 'مقاييس اللغة', 'صح': 'الصحاح', 'قم': 'القاموس المحيط', 'ته': 'تهذيب اللغة',
         'عي': 'العين', 'وس': 'المعجم الوسيط', 'نه': 'النهاية في غريب الحديث والأثر', 'عص': 'معجم اللغة العربية المعاصرة',
         'أس': 'أساس البلاغة', 'مف': 'المفردات في غريب القرآن'}
MAXW = int(os.environ.get('MAXW', 180)); CAP = int(os.environ.get('CAP', 1200)); MINW = 6
_WS = re.compile(r'\s+')
def rows(o):
    r = o['r']
    for k, t in o['texts'].items():
        nm = NAMES.get(k)
        if not nm: continue
        t = _WS.sub(' ', t).strip(); n = len(t.split())
        if not (MINW <= n <= MAXW): continue
        yield dict(task='lexicon', shard='lexicon', src=k, root=r, text=QTAG + '\nما ورد في «' + nm + '» في مادة (' + r + ')؟\n' + ATAG + '\n' + t)
def build(fp):
    random.seed(11); by = collections.defaultdict(list)
    for l in open(fp, encoding='utf-8'):
        o = json.loads(l)
        for x in rows(o): by[x['src']].append(x)
    train, held = [], []
    for k, L in by.items():
        random.shuffle(L)
        h = [x for x in L if zlib.crc32(x['root'].encode()) % 10 == 0]; t = [x for x in L if zlib.crc32(x['root'].encode()) % 10 != 0]
        train += t[:CAP]; held += h[:max(20, CAP // 10)]
        print(NAMES[k], 'متاح', len(L), 'تدريب', min(len(t), CAP), 'محجوز', min(len(h), max(20, CAP // 10)), flush=True)
    return train, held
if __name__ == '__main__':
    fp = os.environ.get('LEX_FILE')
    if not fp:
        from huggingface_hub import hf_hub_download, HfApi
        T = os.environ.get('HF_TOKEN'); R = 'kaledgmal/nawa-books-private'; a = HfApi(token=T)
        if not a.dataset_info(R).private: print('المستودع عام؛ لا عمل'); sys.exit(3)
        p = hf_hub_download('kaledgmal/nawa-data', 'full_bundle_plain.rar', repo_type='dataset', token=T)
        out = '/tmp/bundle'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out); ok = False
        for c in (['7z', 'x', '-y', '-o' + out, p], ['7zz', 'x', '-y', '-o' + out, p], ['bsdtar', '-xf', p, '-C', out]):
            if shutil.which(c[0]) and subprocess.run(c, capture_output=True).returncode == 0: ok = True; break
        if not ok:
            subprocess.run(['sudo', 'apt-get', 'install', '-y', '-qq', 'unar'], capture_output=True); ok = subprocess.run(['unar', '-q', '-f', '-o', out, p], capture_output=True).returncode == 0
        for d, _, fs in os.walk(out):
            for f in fs:
                if f == 'lexicon_roots.jsonl': fp = os.path.join(d, f)
        print('extracted', ok, bool(fp), flush=True)
        if not fp: sys.exit(2)
    train, held = build(fp)
    os.makedirs('/tmp/d', exist_ok=True)
    for name, rs in (('lexicon_sft.jsonl', train), ('lexicon_sft_held.jsonl', held)):
        L = sorted(len(x['text'].split()) for x in rs) or [0]; print(name, 'أمثلة', len(rs), '| كلمات: وسيط', L[len(L) // 2], 'أقصى', L[-1], flush=True)
        with open('/tmp/d/' + name, 'w', encoding='utf8') as f:
            for r in rs: f.write(json.dumps(r, ensure_ascii=False) + '\n')
        if not os.environ.get('LEX_FILE'):
            a.upload_file(path_or_fileobj='/tmp/d/' + name, path_in_repo='lexicon/' + name, repo_id=R, repo_type='dataset'); print('رُفع', name, flush=True)
    x = train[0] if train else None
    if x: print('--- عيّنة'); print(x['text'][:600], flush=True)
