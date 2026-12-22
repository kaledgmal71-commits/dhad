# ينتقي من الشظايا الخام المجموعة (data/<src>/*.jsonl.gz في kaledgmal/nawa-data) ما يخدم التخصص فقط، ويكتبه في sel/<src>/ ويدوّن
# الملفات المنجزة في sel/<src>/_done.json فيستأنف من حيث وقف. يُعلَّم المصدر في sources.json بـ serve (gated يُنتقى، domain يُنسخ كما هو لا حاجة له، off يُتجاهل).
# الاستعمال: python3 select_domain.py <src> [--budget-min N]    (SEL_LOCAL=مجلد لاختبار بلا شبكة)
import os, sys, gzip, json, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import domain_gate as G
REPO = 'kaledgmal/nawa-data'


def select_file(inp, outp, serve='gated'):
    """يقرأ شظية خام ويكتب المقبول فقط. يعيد (مقروء، مقبول، حروف مقبولة)."""
    r = k = ch = 0
    with gzip.open(inp, 'rt', encoding='utf8') as fi, gzip.open(outp, 'wt', encoding='utf8') as fo:
        for ln in fi:
            try: d = json.loads(ln); t = d['text']
            except Exception: continue
            r += 1
            ok, _ = G.passes(t, serve)
            if not ok: continue
            dens, kd, _, _ = G.score(t)
            d['dens'] = dens; d['kd'] = kd; fo.write(json.dumps(d, ensure_ascii=False) + '\n'); k += 1; ch += len(t)
    return r, k, ch


def main():
    src = sys.argv[1]; budget = float(sys.argv[sys.argv.index('--budget-min') + 1]) * 60 if '--budget-min' in sys.argv else 300 * 60
    reg = {x['id']: x for x in json.load(open(os.path.join(HERE, 'sources.json'), encoding='utf8'))['sources']}
    serve = reg.get(src, {}).get('serve', 'gated')
    if serve != 'gated': print('المصدر', src, 'سياسته', serve, '— لا انتقاء'); return
    local = os.environ.get('SEL_LOCAL'); t0 = time.time(); work = '/tmp/sel'; os.makedirs(work, exist_ok=True)
    if local:
        raw = sorted(f for f in os.listdir(os.path.join(local, 'data', src)) if f.endswith('.jsonl.gz')); done = {}
        dp = os.path.join(local, 'sel', src, '_done.json')
        if os.path.exists(dp): done = json.load(open(dp))
    else:
        from huggingface_hub import HfApi, hf_hub_download
        api = HfApi(token=os.environ['HF_TOKEN']); fl = api.list_repo_files(REPO, repo_type='dataset')
        raw = sorted(os.path.basename(f) for f in fl if f.startswith('data/%s/' % src) and f.endswith('.jsonl.gz'))
        try: done = json.load(open(hf_hub_download(REPO, 'sel/%s/_done.json' % src, repo_type='dataset', token=os.environ['HF_TOKEN'], force_download=True)))
        except Exception: done = {}
    done.setdefault('files', {}); todo = [f for f in raw if f not in done['files']]
    print(src, 'خام', len(raw), 'منتقى سابقًا', len(done['files']), 'بقي', len(todo), flush=True)
    per = None
    for f in todo:
        if per is not None and time.time() - t0 + per * 1.3 > budget: print('انتهت الميزانية؛ يستأنف التشغيل التالي', flush=True); break
        t1 = time.time(); out = os.path.join(work, f)
        if local: inp = os.path.join(local, 'data', src, f)
        else: inp = hf_hub_download(REPO, 'data/%s/%s' % (src, f), repo_type='dataset', token=os.environ['HF_TOKEN'], local_dir=work + '/raw')
        r, k, ch = select_file(inp, out, serve)
        if local:
            os.makedirs(os.path.join(local, 'sel', src), exist_ok=True); os.replace(out, os.path.join(local, 'sel', src, f))
        else:
            if k: api.upload_file(path_or_fileobj=out, path_in_repo='sel/%s/%s' % (src, f), repo_id=REPO, repo_type='dataset')
            os.remove(out); os.remove(inp)
        done['files'][f] = {'read': r, 'kept': k, 'chars': ch}
        tot_r = sum(v['read'] for v in done['files'].values()); tot_k = sum(v['kept'] for v in done['files'].values())
        done['read'] = tot_r; done['kept'] = tot_k; done['chars'] = sum(v['chars'] for v in done['files'].values())
        dj = json.dumps(done, ensure_ascii=False)
        if local: open(os.path.join(local, 'sel', src, '_done.json'), 'w').write(dj)
        else: api.upload_file(path_or_fileobj=dj.encode(), path_in_repo='sel/%s/_done.json' % src, repo_id=REPO, repo_type='dataset')
        per = time.time() - t1
        print('%s: قُرئ %d قُبل %d (%.2f%%) %d حرفًا في %.0f ث' % (f, r, k, 100 * k / max(1, r), ch, per), flush=True)


if __name__ == '__main__': main()
