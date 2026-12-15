# يفحص مستودعات أوزان نواة على Hugging Face: هل الأوزان متناهية (لا NaN/inf)؟ ويبحث في تاريخ الإيداعات عن آخر نسخة سليمة.
import os, sys, json, shutil, tempfile
import numpy as np
from huggingface_hub import HfApi, hf_hub_download
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T)
def finite(path):
    z = np.load(path); bad = []; n = 0
    for k in z.files:
        a = z[k]; n += a.size
        if not np.isfinite(a).all(): bad.append((k, int((~np.isfinite(a)).sum())))
    return n, bad
for repo in ['kaledgmal/nawa-lm', 'kaledgmal/nawa-L2', 'kaledgmal/nawa-L3']:
    print('=====', repo, flush=True)
    try: commits = api.list_repo_commits(repo)
    except Exception as e: print('تعذّر:', repr(e)[:150]); continue
    print('عدد الإيداعات:', len(commits))
    for c in commits[:6]: print(' ', c.commit_id[:8], str(c.created_at)[:16], c.title[:70])
    found = False
    for c in commits[:14]:
        d = tempfile.mkdtemp()
        try:
            f = hf_hub_download(repo, 'nawa_lm.npz', revision=c.commit_id, token=T, local_dir=d)
        except Exception as e:
            shutil.rmtree(d, ignore_errors=True); continue
        try:
            n, bad = finite(f); meta = ''
            try: meta = open(hf_hub_download(repo, 'nawa_lm.json', revision=c.commit_id, token=T, local_dir=d)).read()[:260]
            except Exception: pass
            print('  rev', c.commit_id[:8], str(c.created_at)[:16], 'سليمة' if not bad else 'NaN في %d مصفوفة (مثال %s)' % (len(bad), bad[:2]), '| عناصر', n, '|', meta, flush=True)
            if not bad: found = True; shutil.rmtree(d, ignore_errors=True); break
        finally: shutil.rmtree(d, ignore_errors=True)
    print('آخر نسخة سليمة موجودة:', found, flush=True)
