# يجمع حالات المصادر (state/*.json وstate.json القديم) في مقاييس واحدة تُنشر للنافذة الحية. لا نص هنا.
import os, json, glob, datetime as dt
from huggingface_hub import HfApi, hf_hub_download
REG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sources.json'), encoding='utf8')); REPO = REG['hf_repo']; TOK = os.environ.get('HF_TOKEN')
api = HfApi(token=TOK); src = {}; log = []
files = api.list_repo_files(REPO, repo_type='dataset')
def get(n): return json.load(open(hf_hub_download(REPO, n, repo_type='dataset', token=TOK, local_dir='/tmp/agg')))
if 'state.json' in files:
    o = get('state.json'); src.update(o.get('sources', {})); log += o.get('log', [])
for f in files:
    if f.startswith('state/') and f.endswith('.json'):
        o = get(f); src.update(o.get('sources', {})); log += o.get('log', [])   # الأحدث (لكل مصدر) يغلب القديم
log = sorted(log, key=lambda x: x['t'])[-20:]
raw = {}; prp = {}
for f in files:
    if f.startswith('data/') and f.endswith('.jsonl.gz'): raw[f.split('/')[1]] = raw.get(f.split('/')[1], 0) + 1
    if f.startswith('prep/') and f.endswith('.jsonl.gz'): prp[f.split('/')[1]] = prp.get(f.split('/')[1], 0) + 1
prep = {}
for k in set(raw) | set(prp):
    o = {'raw': raw.get(k, 0), 'prepared': prp.get(k, 0)}
    if 'prep-stats/%s.json' % k in files:
        st = get('prep-stats/%s.json' % k); d = max(1, st['docs']); o.update({'docs': st['docs'], 'chars': st['chars'], 'morph_cov': round(st['mc_sum'] / d, 4), 'diacritic_ratio': round(st['dia_sum'] / d, 4)})
    prep[k] = o
workers = []
for f in files:
    if f.startswith('worker/') and f.endswith('.json'): workers.append(get(f))
tot = {'docs': sum(v['docs_out'] for v in src.values()), 'chars': sum(v['chars_out'] for v in src.values()), 'sources': len(src)}
pub = {'updated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'totals': tot, 'sources': {k: {x: v.get(x) for x in ('docs_out', 'chars_out', 'runs', 'offset', 'license', 'commercial_ok')} for k, v in src.items()}, 'log': log, 'prep': prep, 'workers': workers}
os.makedirs('/tmp/nawa-data', exist_ok=True); json.dump(pub, open('/tmp/nawa-data/data-metrics.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1); print(tot)
