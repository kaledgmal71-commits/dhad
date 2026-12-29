# يقيس جودة شظايا التدريب العام (prep/*) بالعيّنة: حجم كل مصدر، التكرار التام للوثائق والفقرات، القصير، نسبة العربية،
# التكرار الداخلي (نسبة 4-غرامات الكلمات الفريدة)، وأكثر الأسطر تكرارًا (حشو). الغرض: قرار تصفية يوفّر ساعات GPU الشحيحة.
import os, re, gzip, json, random, hashlib, collections
from huggingface_hub import HfApi, hf_hub_download
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T); R = 'kaledgmal/nawa-data'
files = [(f.path, f.size) for f in api.list_repo_tree(R, repo_type='dataset', path_in_repo='prep', recursive=True) if hasattr(f, 'size') and f.path.endswith('.jsonl.gz')]
by = collections.defaultdict(list)
for p, s in files: by[p.split('/')[1]].append((p, s))
print('المصادر (عدد الشظايا، حجمها المضغوط MB):', {k: (len(v), round(sum(s for _, s in v) / 1e6)) for k, v in sorted(by.items())}, flush=True)
DIA = re.compile('[ً-ْـٰ]'); W = re.compile('[ء-يٱ]+'); H = lambda s: hashlib.md5(s.encode('utf8')).hexdigest()
random.seed(5); LIM = int(os.environ.get('PER_SRC_CHARS', 12_000_000)); out = {}
doc_seen = set(); par_seen = collections.Counter(); line_ct = collections.Counter()
for src, lst in sorted(by.items()):
    random.shuffle(lst); docs = []; n = 0
    for p, _ in lst[:4]:
        lp = hf_hub_download(R, p, repo_type='dataset', token=T, local_dir='/tmp/nd')
        for ln in gzip.open(lp, 'rt', encoding='utf8'):
            try: r = json.loads(ln); t = r.get('text') or r.get('content') or ''
            except Exception: continue
            if t: docs.append(t); n += len(t)
            if n >= LIM: break
        if n >= LIM: break
    st = collections.Counter(); ar = []; rep = []
    for t in docs:
        st['docs'] += 1; st['chars'] += len(t)
        if len(t) < 200: st['short<200'] += 1
        L = [c for c in t if c.isalpha()]; a = (sum(1 for c in L if 'ء' <= c <= 'ي' or c == 'ٱ') / len(L)) if L else 0; ar.append(a)
        if a < 0.8: st['arabic<0.8'] += 1
        ws = W.findall(DIA.sub('', t))
        if len(ws) >= 40:
            g = [' '.join(ws[i:i + 4]) for i in range(len(ws) - 3)]; u = len(set(g)) / len(g); rep.append(u)
            if u < 0.5: st['repetitive(unique4g<0.5)'] += 1
        h = H(DIA.sub('', t).strip()[:2000])
        if h in doc_seen: st['dup_doc'] += 1
        doc_seen.add(h)
        for par in re.split(r'\n{1,}', t):
            par = par.strip()
            if len(par) < 40: continue
            hp = H(DIA.sub('', par)); st['paras'] += 1
            if par_seen[hp]: st['dup_para'] += 1
            par_seen[hp] += 1
            if len(par) < 120: line_ct[par[:100]] += 1
    d = st['docs'] or 1
    out[src] = {'docs': d, 'MB': round(st['chars'] / 1e6, 1), 'avg_chars': round(st['chars'] / d), 'short%': round(100 * st['short<200'] / d, 1), 'nonarabic%': round(100 * st['arabic<0.8'] / d, 1), 'repetitive%': round(100 * st['repetitive(unique4g<0.5)'] / d, 1), 'dup_doc%': round(100 * st['dup_doc'] / d, 1), 'dup_para%': round(100 * st['dup_para'] / max(1, st['paras']), 1), 'mean_unique4g': round(sum(rep) / max(1, len(rep)), 3)}
    print(src, json.dumps(out[src], ensure_ascii=False), flush=True)
print('أكثر الأسطر القصيرة تكرارًا (حشو محتمل):', json.dumps(line_ct.most_common(15), ensure_ascii=False), flush=True)
print('نتيجة التجربة جودة', json.dumps(out, ensure_ascii=False), flush=True)
