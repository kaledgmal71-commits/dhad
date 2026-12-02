# محطة التجهيز: تأخذ شظايا الاستيعاب الخام وتُجري عليها عتاد نواة (محلل صرفي، مجزّئ، فحوص التشكيل والجودة) وتكتب شظية مجهّزة
# بحقول قياس لكل وثيقة تُستعمل في الانتقاء والتوزين للتدريب؛ لا تغيّر النص. الخرج: prep/<مصدر>/<شظية>.jsonl.gz على HF + مقاييس عامة.
# الاستعمال: prepare.py --source ID [--max-shards N]. الشظية المجهّزة وجودُ ملفها علامةُ إنجازها (فلا تتزاحم المهام).
import os, sys, json, gzip, re, time, subprocess, hashlib, collections
HERE = os.path.dirname(os.path.abspath(__file__)); REG = json.load(open(HERE + '/sources.json', encoding='utf8')); REPO = REG['hf_repo']
TOKEN = os.environ.get('HF_TOKEN'); WORK = os.environ.get('WORK', '/tmp/nawa-prep'); os.makedirs(WORK, exist_ok=True)
T0 = time.time(); BUDGET = float(os.environ.get('BUDGET_MIN') or 300) * 60
WORD = re.compile(r'[ء-يٱ]+'); DIAC = re.compile(r'[ً-ْٰ]'); LAT = re.compile(r'[A-Za-z]')


def morph_cov(words):
    """نسبة الكلمات الفريدة التي حلّلها المحلل الصرفي؛ دفعة واحدة إلى Node (ذاكرة مخبّأة لكل كلمة فريدة)."""
    p = subprocess.run(['node', HERE + '/morph_batch.js'], input=json.dumps(words), capture_output=True, text=True, encoding='utf8')
    if p.returncode: raise RuntimeError('المحلل الصرفي: ' + p.stderr[-300:])
    return json.loads(p.stdout)


def doc_metrics(t, tok):
    ws = WORD.findall(t); n = max(1, len(ws)); chars = max(1, len(t))
    ids = tok.encode(t[:4000]).ids if tok else []
    return {'w': len(ws), 'dia': round(len(DIAC.findall(t)) / chars, 4), 'lat': round(len(LAT.findall(t)) / chars, 4),
            'fert': round(len(ids) / max(1, len(WORD.findall(t[:4000]))), 3) if tok else None}


def main():
    from huggingface_hub import HfApi, hf_hub_download
    src = sys.argv[sys.argv.index('--source') + 1]; mx = int(sys.argv[sys.argv.index('--max-shards') + 1]) if '--max-shards' in sys.argv else 10**9
    api = HfApi(token=TOKEN); files = api.list_repo_files(REPO, repo_type='dataset')
    raw = sorted(f for f in files if f.startswith('data/%s/' % src) and f.endswith('.jsonl.gz')); done = {f for f in files if f.startswith('prep/%s/' % src)}
    todo = [f for f in raw if 'prep/' + f[5:] not in done]
    if '--reverse' in sys.argv: todo.reverse()   # العامل المحلي يبدأ من الطرف الآخر فلا يزاحم Actions على الشظية نفسها
    todo = todo[:mx]; print('مصدر', src, 'خام', len(raw), 'مجهّز', len(done), 'مطلوب', len(todo), flush=True)
    tok = None
    try:
        from tokenizers import Tokenizer
        tok = Tokenizer.from_file(hf_hub_download('kaledgmal/nawa-lm-base', 'tokenizer.json', token=TOKEN, local_dir=WORK + '/tk'))
    except Exception as e: print('لا مجزّئ:', repr(e)[:120], flush=True)
    stats = {'shards': 0, 'docs': 0, 'chars': 0, 'words': 0, 'mc_sum': 0.0, 'dia_sum': 0.0}
    try: stats.update(json.load(open(hf_hub_download(REPO, 'prep-stats/%s.json' % src, repo_type='dataset', token=TOKEN, local_dir=WORK + '/st'))))
    except Exception: pass
    rep = {'source': src, 'shards': 0, 'docs': 0, 'chars': 0, 'words': 0, 'morph_cov_sum': 0.0, 'morph_err': 0, 'seconds': 0.0}
    for f in todo:
        if time.time() - T0 > BUDGET: break
        t1 = time.time(); p = hf_hub_download(REPO, f, repo_type='dataset', token=TOKEN, local_dir=WORK + '/dl')
        docs = [json.loads(l) for l in gzip.open(p, 'rt', encoding='utf8')]
        uniq = sorted({w for d in docs for w in set(WORD.findall(d['text']))}); idx = {w: i for i, w in enumerate(uniq)}
        cov = morph_cov(uniq); rep['morph_err'] += sum(1 for c in cov if c == 2)
        outp = WORK + '/out.jsonl.gz'
        with gzip.open(outp, 'wt', encoding='utf8') as g:
            for d in docs:
                m = doc_metrics(d['text'], tok); ws = set(WORD.findall(d['text']))
                m['mc'] = round(sum(1 for w in ws if cov[idx[w]] == 1) / max(1, len(ws)), 4)   # تغطية صرفية للكلمات الفريدة في الوثيقة
                d.update(m); g.write(json.dumps(d, ensure_ascii=False) + '\n')
                rep['docs'] += 1; rep['chars'] += len(d['text']); rep['words'] += m['w']; rep['morph_cov_sum'] += m['mc']
        api.upload_file(path_or_fileobj=outp, path_in_repo='prep/' + f[5:], repo_id=REPO, repo_type='dataset')
        sh = {'docs': 0, 'chars': 0, 'words': 0, 'mc_sum': 0.0, 'dia_sum': 0.0}
        for l in gzip.open(outp, 'rt', encoding='utf8'):
            d = json.loads(l); sh['docs'] += 1; sh['chars'] += len(d['text']); sh['words'] += d['w']; sh['mc_sum'] += d['mc']; sh['dia_sum'] += d['dia']
        for k, v in sh.items(): stats[k] += v
        stats['shards'] += 1; stats['updated'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        sp = WORK + '/stats.json'; json.dump(stats, open(sp, 'w', encoding='utf8')); api.upload_file(path_or_fileobj=sp, path_in_repo='prep-stats/%s.json' % src, repo_id=REPO, repo_type='dataset')
        rep['shards'] += 1; rep['seconds'] += time.time() - t1; print('شظية', f, 'وثائق', len(docs), 'فريدة', len(uniq), 'ثوانٍ', round(time.time() - t1), flush=True)
    rep['morph_cov_mean'] = round(rep['morph_cov_sum'] / max(1, rep['docs']), 4); rep.pop('morph_cov_sum')
    json.dump(rep, open(WORK + '/prep-report.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1); print(json.dumps(rep, ensure_ascii=False), flush=True)


if __name__ == '__main__': main()
