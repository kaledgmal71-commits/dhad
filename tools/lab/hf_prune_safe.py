# تقليم نسخ الأوزان القديمة بحذر جراحي. الافتراضي تجفيف؛ APPLY=1 للتنفيذ. REPOS قائمة مفصولة بفواصل بترتيب التنفيذ (الأصغر أولًا كحقل تجربة).
# الضمانات قبل أي حذف في مستودع: (١) الملف الحالي nawa_lm.npz موجود ومتناهي القيم (لا NaN/Inf) وإلا يُتخطّى المستودع؛
# (٢) لا يُحذف أي إصدار يطابق sha256 لأي ملف حالي في أي مستودع خاص؛ (٣) يُبقى أحدث إصدار قديم لكل ملف حرج هامشَ أمان؛
# (٤) بعد الحذف تُقارن قائمة الملفات الحالية (اسم، حجم، sha256) بما قبله وتُعاد قراءة الأوزان؛ أي اختلاف يوقف كل شيء فورًا.
import os, sys, collections, tempfile, shutil
import numpy as np
from huggingface_hub import HfApi, hf_hub_download
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T); APPLY = os.environ.get('APPLY') == '1'
REPOS = [r for r in os.environ.get('REPOS', '').split(',') if r]
if not REPOS: sys.exit('REPOS فارغ')
KEEP_PREV = ('last.pt', 'nawa_lm.npz')
def snapshot(rid):
    info = api.repo_info(rid, repo_type='model', files_metadata=True)
    return {s.rfilename: (s.size, s.lfs.sha256 if getattr(s, 'lfs', None) else None) for s in info.siblings}
def finite(rid):
    p = hf_hub_download(rid, 'nawa_lm.npz', token=T, local_dir=tempfile.mkdtemp())
    try:
        z = np.load(p); n = bad = 0
        for k in z.files:
            a = z[k]
            if a.dtype.kind == 'f': n += 1; bad += 0 if np.isfinite(a).all() else 1
        return n > 0 and bad == 0, n, bad
    finally: shutil.rmtree(os.path.dirname(p), ignore_errors=True)
# كل الشاهات الحالية في كل المستودعات الخاصة (قاعدة ٢)
protect = set()
for it in api.list_models(author='kaledgmal'):
    try:
        for s in api.repo_info(it.id, repo_type='model', files_metadata=True).siblings:
            if getattr(s, 'lfs', None): protect.add(s.lfs.sha256)
    except Exception as e: print('تعذّر قراءة', it.id, repr(e)[:80], flush=True); sys.exit('لا حذف مع نقص في خريطة الحماية')
print('شاهات محمية', len(protect), flush=True)
freed = 0
for rid in REPOS:
    before = snapshot(rid)
    if 'nawa_lm.npz' not in before or before['nawa_lm.npz'][0] < 1e6: print(rid, '| تخطٍّ: لا nawa_lm.npz حالي سليم الحجم', flush=True); continue
    ok, n, bad = finite(rid)
    print(rid, '| سلامة الحالي: %d مصفوفة، غير متناهية %d' % (n, bad), flush=True)
    if not ok: print('   تخطٍّ: الأوزان الحالية غير سليمة؛ لا يُحذف شيء هنا', flush=True); continue
    lfs = list(api.list_lfs_files(rid, repo_type='model'))
    old = [f for f in lfs if f.file_oid not in protect]
    keep = set()
    for name in KEEP_PREV:
        v = sorted([f for f in old if f.filename == name], key=lambda f: str(f.pushed_at), reverse=True)
        if v: keep.add(v[0].file_oid)
    dele = [f for f in old if f.file_oid not in keep]
    sz = sum(f.size for f in dele); kept = sum(f.size for f in old if f.file_oid in keep)
    print('   قديم %d نسخة | سيُحذف %d نسخة = %.2f GB | هامش مُبقى %.2f GB | %s' % (len(old), len(dele), sz / 1e9, kept / 1e9, dict(collections.Counter(f.filename for f in dele))), flush=True)
    if not (APPLY and dele): continue
    api.permanently_delete_lfs_files(rid, dele, rewrite_history=True, repo_type='model')
    after = snapshot(rid)
    if after != before: print('   !! اختلفت قائمة الملفات الحالية بعد الحذف:', before, after, flush=True); sys.exit('توقّف فورًا')
    ok2, n2, bad2 = finite(rid)
    if not ok2 or n2 != n: print('   !! الأوزان بعد الحذف غير سليمة', n2, bad2, flush=True); sys.exit('توقّف فورًا')
    left = list(api.list_lfs_files(rid, repo_type='model'))
    print('   تمّ؛ الملفات الحالية كما كانت والأوزان سليمة؛ المتبقي %d نسخة = %.2f GB' % (len(left), sum(f.size for f in left) / 1e9), flush=True)
    freed += sz
print(('حُرّر %.2f GB' % (freed / 1e9)) if APPLY else 'تجفيف: لم يُحذف شيء', flush=True)
