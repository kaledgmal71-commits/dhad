# يحذف إصدارات LFS القديمة (غير الحالية) من مستودعات محدَّدة لتحرير حصة التخزين الخاصة. الافتراضي تجفيف بلا حذف؛ APPLY=1 للتنفيذ.
# القاعدة: لا يُمَسّ أي ملف يطابق sha256 الملف الحالي في أي مستودع؛ ولا يُنفَّذ إلا على المستودعات المسمّاة في REPOS.
import os, sys, collections
from huggingface_hub import HfApi
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T); APPLY = os.environ.get('APPLY') == '1'
REPOS = [r for r in os.environ.get('REPOS', '').split(',') if r]
if not REPOS: sys.exit('REPOS فارغ')
freed = 0
for rid in REPOS:
    info = api.repo_info(rid, repo_type='model', files_metadata=True)
    cur = {s.lfs.sha256 for s in info.siblings if getattr(s, 'lfs', None)}
    old = [f for f in api.list_lfs_files(rid, repo_type='model') if f.file_oid not in cur]
    sz = sum(f.size for f in old); by = collections.Counter(f.filename for f in old)
    print('%s | حالي محفوظ %d ملفًّا | قديم %d نسخة = %.2f GB | %s' % (rid, len(cur), len(old), sz / 1e9, dict(by)), flush=True)
    if APPLY and old:
        api.permanently_delete_lfs_files(rid, old, rewrite_history=True, repo_type='model')
        left = [f for f in api.list_lfs_files(rid, repo_type='model')]
        print('   حُذف؛ المتبقي %d نسخة = %.2f GB' % (len(left), sum(f.size for f in left) / 1e9), flush=True)
        freed += sz
print(('حُرّر %.2f GB' % (freed / 1e9)) if APPLY else 'تجفيف: لم يُحذف شيء', flush=True)
