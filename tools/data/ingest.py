# محطة البيانات: تستوعب مصدرًا مفتوحًا بجرعة محدودة ← تطبيع ← جودة ← إزالة تكرار ← شظية jsonl.gz ← رفع إلى HF (خاص) مع حالة التقدّم.
# الاستعمال: ingest.py [--source ID] [--max-docs N]. بلا --source يختار المصدر الأقل استيعابًا. لا يُدفع نص إلى مستودع GitHub.
import os, sys, io, json, gzip, time, glob, re, subprocess, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import process as P

HERE = os.path.dirname(os.path.abspath(__file__)); REG = json.load(open(HERE + '/sources.json', encoding='utf8'))
REPO = REG['hf_repo']; TOKEN = os.environ.get('HF_TOKEN'); WORK = os.environ.get('WORK', '/tmp/nawa-data'); os.makedirs(WORK, exist_ok=True)
T0 = time.time(); BUDGET = float(os.environ.get('BUDGET_MIN') or 300) * 60   # لا يتجاوز ميزانية الزمن؛ يرفع ما أنجز ويقف


def now(): return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def hf():
    from huggingface_hub import HfApi
    return HfApi(token=TOKEN)


def load_state(only=None):
    from huggingface_hub import hf_hub_download
    api = hf()
    try: api.create_repo(REPO, repo_type='dataset', private=True, exist_ok=True)
    except Exception as e: print('create_repo', repr(e)[:120], flush=True)
    st = {'sources': {}, 'totals': {}}; seen = b''
    def dl(name):
        return hf_hub_download(REPO, name, repo_type='dataset', token=TOKEN, local_dir=WORK + '/dl')
    if only:   # وضع التوازي: حالة وبصمات لكل مصدر على حدة فلا تتزاحم المهام؛ الأصل القديم المشترك يُورَّث مرة واحدة
        try: st = json.load(open(dl('state/%s.json' % only))); seen = open(dl('seen/%s.bin' % only), 'rb').read()
        except Exception:
            try: old = json.load(open(dl('state.json'))); st = {'sources': {only: old['sources'][only]} if only in old.get('sources', {}) else {}, 'totals': {}}
            except Exception: print('حالة جديدة', flush=True)
            try: seen = open(dl('seen.bin'), 'rb').read()
            except Exception: pass
        return st, {seen[i:i + 8] for i in range(0, len(seen) - 7, 8)}
    try: st = json.load(open(dl('state.json')))
    except Exception: print('حالة جديدة', flush=True)
    try: seen = open(dl('seen.bin'), 'rb').read()
    except Exception: pass
    return st, {seen[i:i + 8] for i in range(0, len(seen) - 7, 8)}


def pick(st, only):
    cs = [s for s in REG['sources'] if (not only or s['id'] == only) and s.get('serve') != 'off']   # المصدر الموقوف لا يُجمع أبدًا
    if not cs: print('لا مصدر مسموح بجمعه (serve=off)'); sys.exit(0)
    return min(cs, key=lambda s: st['sources'].get(s['id'], {}).get('docs_out', 0) / max(1, s.get('weight', 1)))


def hf_docs(s, off, n):
    from datasets import load_dataset, get_dataset_config_names
    cfg = s.get('config')
    if not cfg and s.get('config_suffix'): cfg = next(c for c in get_dataset_config_names(s['repo']) if c.endswith(s['config_suffix']))   # أحدث إصدار يطابق اللاحقة
    ds = load_dataset(s['repo'], cfg, split=s['split'], streaming=True, token=TOKEN)
    if off: ds = ds.skip(off)
    for i, r in enumerate(ds):
        if i >= n or time.time() - T0 > BUDGET: return
        yield r[s['field']]


def openiti_docs(s, done):
    todo = [c for c in s['centuries'] if c not in done][:s.get('per_run_centuries', 2)]
    for c in todo:
        d = f'{WORK}/oi/{c}'
        if not os.path.isdir(d):
            r = subprocess.run(f'GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/OpenITI/{c} {d}', shell=True, capture_output=True, text=True)
            if r.returncode: print('تعذّر الاستنساخ', c, r.stderr[-150:], flush=True); continue
        for p in sorted(glob.glob(d + '/data/*/*/*-ara*')):
            if p.endswith(('.yml', '.md', '.json')): continue
            if time.time() - T0 > BUDGET: return
            try: raw = open(p, encoding='utf8', errors='ignore').read()
            except Exception: continue
            _, _, body = raw.partition('#META#Header#End#')
            ls = []
            for ln in (body or raw).split('\n'):
                if ln.startswith('#META#') or ln.startswith('######OpenITI#'): continue
                ln = re.sub(r'PageV\d+P\d+|ms\d+|@\w+\S*|~~|\|+|^#+ ?|^\$+|CHECK \[[^\]]*\]|\(ق?\d+[أب]\)', ' ', ln); ln = re.sub(r'\s+', ' ', ln).strip()
                if ln and re.search('[؀-ۿ]', ln): ls.append(ln)
            yield '\n'.join(ls)
        done.append(c)


def main():
    only = sys.argv[sys.argv.index('--source') + 1] if '--source' in sys.argv else None
    st, seen = load_state(only); s = pick(st, only); ss = st['sources'].setdefault(s['id'], {'offset': 0, 'docs_out': 0, 'chars_out': 0, 'runs': 0, 'centuries_done': []})
    n = int(sys.argv[sys.argv.index('--max-docs') + 1]) if '--max-docs' in sys.argv else s.get('per_run', 100000)
    print('المصدر', s['id'], 'من', ss['offset'], 'حتى', n, 'وثيقة', flush=True)
    dd = P.Dedup(seen); cnt = [0]
    if s['kind'] == 'hf':
        def gen():
            for t in hf_docs(s, ss['offset'], n): cnt[0] += 1; yield t
    else:
        def gen():
            for t in openiti_docs(s, ss['centuries_done']): cnt[0] += 1; yield t
    out, stat = P.process(gen(), dd, serve=s.get('serve', 'gated'))
    ts = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S'); shard = f"data/{s['id']}/{ts}.jsonl.gz"; sp = f'{WORK}/shard.jsonl.gz'
    with gzip.open(sp, 'wt', encoding='utf8') as f:
        for o in out: f.write(json.dumps({'text': o['text'], 'q': o['q'], 'src': s['id']}, ensure_ascii=False) + '\n')
    ss['offset'] += cnt[0]; ss['docs_out'] += stat['out']; ss['chars_out'] += stat['chars_out']; ss['runs'] += 1; ss['license'] = s['license']; ss['commercial_ok'] = s['commercial_ok']; ss['weight'] = s['weight']; ss['tag'] = s['tag']
    tot = {'docs': sum(v['docs_out'] for v in st['sources'].values()), 'chars': sum(v['chars_out'] for v in st['sources'].values()), 'sources': len(st['sources']), 'seen_hashes': len(dd.seen)}
    st['totals'] = tot; st['updated'] = now()
    st.setdefault('log', []).append({'t': now(), 'source': s['id'], 'read': cnt[0], 'kept': stat['out'], 'chars': stat['chars_out'], 'rejected': stat['rej'], 'exact_dup': stat['exact_dup'], 'near_dup': stat['near_dup'], 'minutes': round((time.time() - T0) / 60, 1)}); st['log'] = st['log'][-200:]
    json.dump(st, open(WORK + '/state.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    open(WORK + '/seen.bin', 'wb').write(b''.join(sorted(dd.seen)))
    print('مقبول', stat['out'], 'من', stat['in'], '| أحرف', stat['chars_out'], '| مرفوض', stat['rej'], '| الإجمالي', tot, flush=True)
    api = hf()
    if stat['out']: api.upload_file(path_or_fileobj=sp, path_in_repo=shard, repo_id=REPO, repo_type='dataset')
    sd, so = ('seen/%s.bin' % s['id'], 'state/%s.json' % s['id']) if only else ('seen.bin', 'state.json')
    api.upload_file(path_or_fileobj=WORK + '/seen.bin', path_in_repo=sd, repo_id=REPO, repo_type='dataset')
    api.upload_file(path_or_fileobj=WORK + '/state.json', path_in_repo=so, repo_id=REPO, repo_type='dataset')   # آخرًا: لا يتقدّم المؤشر إلا بعد رفع الشظية
    # مقاييس عامة صغيرة (بلا نص) تُنشر على builder-results للنافذة الحية
    pub = {'updated': st['updated'], 'totals': tot, 'sources': {k: {x: v[x] for x in ('docs_out', 'chars_out', 'runs', 'offset', 'license', 'commercial_ok')} for k, v in st['sources'].items()}, 'log': st['log'][-20:]}
    json.dump(pub, open(WORK + '/data-metrics.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
    print('تم', flush=True)


if __name__ == '__main__': main()
