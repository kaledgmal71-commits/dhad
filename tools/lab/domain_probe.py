# يقيس بوابة التخصص على عيّنات حقيقية من محطة البيانات: نسبة القبول لكل مصدر، وتوزيع الكثافة، وأمثلة مقبولة ومرفوضة. قراءة فقط.
import os, sys, gzip, json, random, collections
sys.path.insert(0, 'tools/data')
import domain_gate as G
from huggingface_hub import HfApi, hf_hub_download
tok = os.environ.get('HF_TOKEN'); api = HfApi(token=tok)
files = api.list_repo_files('kaledgmal/nawa-data', repo_type='dataset')
bysrc = collections.defaultdict(list)
for f in files:
    if f.startswith('data/') and f.endswith('.jsonl.gz'):
        n = os.path.basename(f)
        for s in ('wikipedia_arz', 'wikipedia_ar', 'wikisource_ar', 'fineweb2_arb', 'fineweb2_arz', 'c4_ar', 'openiti'):
            if n.startswith(s + '-') or n.startswith(s + '_') or n.startswith(s + '.'): bysrc[s].append(f); break
print({k: len(v) for k, v in bysrc.items()}, flush=True)
random.seed(7)
for src, fl in sorted(bysrc.items()):
    f = random.choice(fl)
    try: p = hf_hub_download('kaledgmal/nawa-data', f, repo_type='dataset', token=tok)
    except Exception as e: print(src, 'تعذّر', repr(e)[:100]); continue
    rows = []
    with gzip.open(p, 'rt', encoding='utf8') as fh:
        for ln in fh:
            try: rows.append(json.loads(ln)['text'])
            except Exception: continue
            if len(rows) >= 4000: break
    sc = [G.score(t) for t in rows]; rej = collections.Counter(); keep = []; drop = []
    for t, s in zip(rows, sc):
        ok, why = G.passes(t, 'gated')
        if ok: keep.append((s, t))
        else: rej[why] += 1; drop.append((s, t, why))
    ds = sorted(s[0] for s in sc)
    print('\n=====', src, f, 'عيّنة', len(rows), '| مقبول %.1f%%' % (100 * len(keep) / max(1, len(rows))), dict(rej))
    print('كثافة: وسيط %.1f  ٩٠٪ %.1f  ٩٩٪ %.1f' % (ds[len(ds) // 2], ds[int(len(ds) * .9)], ds[int(len(ds) * .99)]))
    for s, t in random.sample(keep, min(3, len(keep))): print('  ✔ %s | %s' % (s[:2], t[:150].replace('\n', ' ')))
    for s, t, why in random.sample([d for d in drop if d[2] == 'خارج التخصص'], min(2, sum(1 for d in drop if d[2] == 'خارج التخصص'))): print('  ✘ %s | %s' % (s[:2], t[:150].replace('\n', ' ')))
