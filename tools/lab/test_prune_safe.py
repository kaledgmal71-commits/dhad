# اختبار منطق التقليم الجراحي بواجهة HF مزيّفة: يحذف الصحيح فقط، يُبقي الهامش، يتخطى الحالي غير السليم، ويتوقف إن اختلفت الملفات الحالية.
import os, sys, types, tempfile, numpy as np, io, contextlib
class O:
    def __init__(s, **k): s.__dict__.update(k)
def make(cur_nan=False, mutate=False):
    tmp = tempfile.mkdtemp(); npz = tmp + '/nawa_lm.npz'
    np.savez(npz, a=np.array([1.0, float('nan') if cur_nan else 2.0], dtype=np.float32))
    cur = {'last.pt': ('SHA_CUR_PT', 900_000_000), 'nawa_lm.npz': ('SHA_CUR_NPZ', 400_000_000)}
    state = dict(lfs=[O(filename='last.pt', file_oid='SHA_CUR_PT', size=900_000_000, pushed_at='2026-12-19T10'), O(filename='last.pt', file_oid='old1', size=900_000_000, pushed_at='2026-12-19T09'),
                      O(filename='last.pt', file_oid='old2', size=900_000_000, pushed_at='2026-12-19T08'), O(filename='last.pt', file_oid='old3', size=900_000_000, pushed_at='2026-12-19T07'),
                      O(filename='nawa_lm.npz', file_oid='SHA_CUR_NPZ', size=400_000_000, pushed_at='2026-12-19T10'), O(filename='nawa_lm.npz', file_oid='oldn1', size=400_000_000, pushed_at='2026-12-19T06'),
                      O(filename='last.pt', file_oid='OTHER_REPO_CUR', size=900_000_000, pushed_at='2026-12-19T05'), O(filename='.preflight', file_oid='pf1', size=10_500_000, pushed_at='2026-12-19T04')], deleted=[])
    class Api:
        def __init__(s, token=None): pass
        def list_models(s, author=None): return [O(id='u/a'), O(id='u/b')]
        def repo_info(s, rid, repo_type=None, files_metadata=False):
            if rid == 'u/b': return O(siblings=[O(rfilename='last.pt', size=1, lfs=O(sha256='OTHER_REPO_CUR'))])
            sib = [O(rfilename=n, size=sz, lfs=O(sha256=sh)) for n, (sh, sz) in cur.items()]
            if mutate and state['deleted']: sib = sib[:1]
            return O(siblings=sib)
        def list_lfs_files(s, rid, repo_type=None): return [f for f in state['lfs'] if f.file_oid not in state['deleted']]
        def permanently_delete_lfs_files(s, rid, files, rewrite_history=True, repo_type=None): state['deleted'] += [f.file_oid for f in files]
    hub = types.ModuleType('huggingface_hub'); hub.HfApi = Api; hub.hf_hub_download = lambda rid, fn, token=None, local_dir=None: (shutil_copy(npz, local_dir))
    return hub, state
import shutil
def shutil_copy(src, d): dst = os.path.join(d, 'nawa_lm.npz'); shutil.copy(src, dst); return dst
def run(apply, **kw):
    hub, state = make(**kw); sys.modules['huggingface_hub'] = hub
    os.environ.update(HF_TOKEN='x', REPOS='u/a', APPLY='1' if apply else '0'); buf = io.StringIO(); code = None
    try:
        with contextlib.redirect_stdout(buf): exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hf_prune_safe.py'), encoding='utf-8').read(), {'__name__': 'x'})
    except SystemExit as e: code = str(e)
    return state, buf.getvalue(), code
ok = bad = 0
def t(c, m):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print('FAIL', m)
st, out, code = run(False); t(st['deleted'] == [], 'التجفيف لا يحذف')
st, out, code = run(True)
t(sorted(st['deleted']) == ['old2', 'old3', 'pf1'], 'يحذف old2 وold3 والـpreflight فقط (%s)' % st['deleted'])
t('old1' not in st['deleted'] and 'oldn1' not in st['deleted'], 'يُبقي أحدث نسخة قديمة لكل ملف حرج هامشَ أمان')
t('SHA_CUR_PT' not in st['deleted'] and 'SHA_CUR_NPZ' not in st['deleted'] and 'OTHER_REPO_CUR' not in st['deleted'], 'لا يمسّ الحالي ولا حالي المستودعات الأخرى')
st, out, code = run(True, cur_nan=True); t(st['deleted'] == [] and 'غير سليمة' in out, 'يتخطى مستودعًا أوزانه الحالية فيها NaN')
st, out, code = run(True, mutate=True); t(code is not None and 'توقّف فورًا' in code, 'يتوقف إن اختلفت قائمة الملفات الحالية بعد الحذف (%s)' % code)
print('نجح', ok, 'فشل', bad); sys.exit(1 if bad else 0)
