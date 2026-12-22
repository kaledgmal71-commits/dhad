# تجهيز المتن: ينزّل المصادر المفتوحة ويستخرج النص العربي فقط، ويكتب ملفًا لكل مصدر + manifest.json (الترخيص والعدّ).
# لا يُدفع أي نص إلى أي مستودع؛ كل شيء داخل مجلد DATA على جهاز التدريب.
import os, re, sys, csv, json, glob, subprocess, collections
DATA = os.environ.get('DATA', '/kaggle/working/data'); SRC = DATA + '/_src'; os.makedirs(SRC, exist_ok=True)
MAXMB = int(os.environ.get('MAX_MB') or 1500)
AR = re.compile(r'[؀-ۿ]')
def ar_ratio(s):
    L = [c for c in s if c.isalpha()]
    return (sum(1 for c in L if '؀' <= c <= 'ۿ') / len(L)) if L else 0.0
def sh(c): return subprocess.run(c, shell=True, capture_output=True, text=True)
def clone(repo, name):
    d = f'{SRC}/{name}'
    if not os.path.isdir(d):
        r = sh(f'GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/{repo} {d}')
        if r.returncode: print('تعذّر الاستنساخ', repo, r.stderr[-200:], flush=True); return None
    return d
manifest = {}
def writer(name, meta):
    f = open(f'{DATA}/{name}.txt', 'w', encoding='utf8'); st = {'docs': 0, 'chars': 0, **meta}; manifest[name] = st
    def w(doc):
        doc = doc.strip()
        if len(doc) < 20 or ar_ratio(doc) < 0.6: return
        if st['chars'] > st.get('cap_mb', MAXMB) * 1e6: return
        f.write(doc + '\n\n'); st['docs'] += 1; st['chars'] += len(doc)
    return w, f
# ١) الحديث (ODbL: للتدريب والإحصاء فقط)
d = clone('mhashim6/Open-Hadith-Data', 'hadith')
if d:
    w, f = writer('hadith', dict(license='ODbL-1.0', tag='hadith', rep=2, source='mhashim6/Open-Hadith-Data'))
    for p in sorted(glob.glob(d + '/**/*.csv', recursive=True)):
        try:
            for row in csv.reader(open(p, encoding='utf8', errors='ignore')):
                if len(row) >= 2: w(row[-1])
        except Exception as e: print('csv', p, e)
    f.close()
# ٢) القرآن (CC-BY-SA)
d = clone('risan/quran-json', 'quran')
if d:
    w, f = writer('quran', dict(license='CC-BY-SA-4.0', tag='quran', rep=4, source='risan/quran-json (tanzil)'))
    for script in ('uthmani', 'simple'):   # نص تنزيل: العثماني مشكول والإملائي البسيط
        p = f'{d}/data/tanzil/{script}.json'
        try:
            for ch, vs in json.load(open(p, encoding='utf8')).items():
                w('\n'.join(v['text'] for v in vs))
        except Exception as e: print('quran', p, e)
    f.close()
# ٣) OpenITI (CC-BY-NC-SA: للاستعمال الشخصي غير التجاري؛ يُوسَم لاستبعاده قبل أي استعمال تجاري)
RELIG = re.compile(r'فقه|تفسير|حديث|عقيد|أصول|قرآن|قراءات|سيرة|تراجم|رجال|علل|مذهب|فتاو|قواعد|توحيد|كلام|شروح|مصطلح|جرح|أحكام|زهد')
CENT = os.environ.get('CENTURIES', '0200AH,0250AH,0300AH,0350AH,0400AH,0450AH,0500AH,0600AH,0700AH,0800AH').split(',')
subj = collections.Counter()
for c in [x for x in CENT if x]:
    d = clone(f'OpenITI/{c}', c)
    if not d: continue
    w, f = writer(f'openiti_{c}', dict(license='CC-BY-NC-SA-4.0', tag='classical', rep=1, source=f'OpenITI/{c}'))
    for p in sorted(glob.glob(d + '/data/*/*/*-ara*')):
        if p.endswith(('.yml', '.md', '.json')): continue
        try: raw = open(p, encoding='utf8', errors='ignore').read()
        except Exception: continue
        head, _, body = raw.partition('#META#Header#End#')
        if not body: body = raw
        m = re.search(r'BookSUBJ\s*::\s*(.+)', head); s = m.group(1) if m else ''
        subj[s.split('::')[0].strip()] += 1
        lines = []
        for ln in body.split('\n'):
            if ln.startswith('#META#') or ln.startswith('######OpenITI#'): continue
            ln = re.sub(r'PageV\d+P\d+|ms\d+|@\w+\S*|~~|\|+|^#+ ?|^\$+|CHECK \[[^\]]*\]|\(ق?\d+[أب]\)', ' ', ln); ln = re.sub(r'\s+', ' ', ln).strip()
            if ln and AR.search(ln): lines.append(ln)
        doc = '\n'.join(lines)
        for _ in range(2 if RELIG.search(s) else 1): w(doc)
    f.close()
json.dump({'subjects_top': subj.most_common(40)}, open(DATA + '/subjects.json', 'w', encoding='utf8'), ensure_ascii=False)
# ٤) العربية العامة (ويكيبيديا)
N = int(os.environ.get('WIKI_DOCS') or 0)
if N:
    try:
        from datasets import load_dataset
        w, f = writer('wiki_ar', dict(license='CC-BY-SA-4.0', tag='general', rep=1, source='wikimedia/wikipedia 20231101.ar'))
        for i, r in enumerate(load_dataset('wikimedia/wikipedia', '20231101.ar', split='train', streaming=True)):
            if i >= N: break
            w(r['text'])
        f.close()
    except Exception as e: print('wiki تعذّرت', e)
# ٥) بيانات ذكاء الجامع المضمَّن (محادثات باستدعاء أدوات مولَّدة من قاعدة الجامع؛ خاصة، للتدريب فقط): JAMI_SFT=1
if os.environ.get('JAMI_SFT') == '1':
    try:
        from huggingface_hub import hf_hub_download
        jp = hf_hub_download('kaledgmal/aljami-sft', 'train.jsonl', repo_type='dataset', token=os.environ.get('HF_TOKEN'), local_dir=SRC)
        st = {'docs': 0, 'chars': 0, 'license': 'private-aljami', 'tag': 'jami', 'rep': int(os.environ.get('JAMI_REP') or 3), 'source': 'kaledgmal/aljami-sft'}; manifest['jami_sft'] = st
        with open(f'{DATA}/jami_sft.txt', 'w', encoding='utf8') as f:
            for ln in open(jp, encoding='utf8'):
                t = json.loads(ln)['text'].replace('\n\n', '\n')
                f.write(t + '\n\n'); st['docs'] += 1; st['chars'] += len(t)
    except Exception as e: print('jami_sft تعذّر', e, flush=True)
# ٦) أجزاء مكتبة نواة (OpenITI/الشاملة المفتوحة): LIB=ilal,... تُقرأ من الفهرس المسطّح وتدخل التدريب بوسم المصدر في أول كل مقطع
if os.environ.get('LIB'):
    import struct, zlib
    from huggingface_hub import hf_hub_download
    for sh_ in [x for x in os.environ['LIB'].split(',') if x]:
        try:
            cx = open(hf_hub_download('kaledgmal/nawa-corpus', f'nawa_{sh_}.cix', repo_type='dataset', token=os.environ.get('HF_TOKEN'), local_dir=SRC), 'rb').read(); N = len(cx) // 4 - 1
            offs = struct.unpack('<%dI' % (N + 1), cx); ck = open(hf_hub_download('kaledgmal/nawa-corpus', f'nawa_{sh_}.chk', repo_type='dataset', token=os.environ.get('HF_TOKEN'), local_dir=SRC), 'rb')
            w, f = writer('lib_' + sh_, dict(license='open-texts', tag='lib', rep=int(os.environ.get('LIB_REP') or 1), source='kaledgmal/nawa-corpus:' + sh_))
            for i in range(N):
                ck.seek(offs[i]); b = ck.read(offs[i + 1] - offs[i]); ml = b[0] | (b[1] << 8); m = b[2:2 + ml].decode('utf8').split('\x1f')
                w(m[0] + (' — ' + m[1] if m[1] else '') + '\n' + zlib.decompress(b[2 + ml:]).decode('utf8'))
            f.close()
        except Exception as e: print('lib تعذّر', sh_, e, flush=True)
# ٧) محطة البيانات (kaledgmal/nawa-data): شظايا مُطبَّعة ومنقّاة ومنزوعة التكرار، يوزَّن كل مصدر بوزنه في state.json. تُقرأ كلها ما دام الحدّ المسموح
if os.environ.get('HF_TOKEN') and os.environ.get('STATION', '1') == '1':
    try:
        import gzip
        from huggingface_hub import HfApi, hf_hub_download
        api = HfApi(token=os.environ['HF_TOKEN']); allf = api.list_repo_files('kaledgmal/nawa-data', repo_type='dataset')
        reg = {x['id']: x for x in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'sources.json'), encoding='utf8'))['sources']}   # الأوزان والتراخيص من السجل لا من حالة قديمة
        raw = {f[5:] for f in allf if f.startswith('data/') and f.endswith('.jsonl.gz')}; prepd = {f[5:] for f in allf if f.startswith('prep/') and f.endswith('.jsonl.gz')}
        use = sorted(('prep/' + r) if r in prepd else ('data/' + r) for r in raw)   # المجهّزة أولى بالاستعمال؛ الخام احتياطًا
        # سياسة المصدر (serve): off لا يدخل؛ gated لا يدخل منه إلا ما انتقته بوابة التخصص (sel/)؛ domain كما هو
        sel = sorted(f[4:] for f in allf if f.startswith('sel/') and f.endswith('.jsonl.gz'))
        by = collections.defaultdict(list)
        for f in use:
            sv = reg.get(f.split('/')[1], {}).get('serve', 'gated')
            if sv == 'domain': by[f.split('/')[1]].append(f)
        for r in sel:
            if reg.get(r.split('/')[0], {}).get('serve', 'gated') == 'gated': by[r.split('/')[0]].append('sel/' + r)
        for src, fs_ in by.items():
            meta = reg.get(src, {})
            w, f = writer('st_' + src, dict(license=meta.get('license', '?'), tag=meta.get('tag', 'station'), rep=int(meta.get('weight', 1)), source='kaledgmal/nawa-data:' + src, commercial_ok=meta.get('commercial_ok', False), cap_mb=int(os.environ.get('STATION_MB') or 300)))
            for fn in fs_:
                for ln in gzip.open(hf_hub_download('kaledgmal/nawa-data', fn, repo_type='dataset', token=os.environ['HF_TOKEN'], local_dir=SRC), 'rt', encoding='utf8'):
                    d = json.loads(ln)
                    if 'lat' in d and (d['lat'] > 0.25 or d['w'] < 30): continue   # انتقاء بحقول التجهيز: لاتينية غالبة أو قِصَر
                    w(d['text'])
            f.close()
    except Exception as e: print('محطة البيانات تعذّرت', repr(e)[:200], flush=True)
json.dump(manifest, open(DATA + '/manifest.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
for k, v in manifest.items(): print(f"{k}: {v['docs']} وثيقة، {v['chars']/1e6:.1f}M حرف، {v['license']}", flush=True)
