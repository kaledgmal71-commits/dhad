# يقيس تخزين LFS الكلي بما فيه الإصدارات القديمة لكل مستودع خاص (الحصة تُحسب عليها لا على الملفات الحالية فقط). قراءة فقط، لا حذف.
import os, collections
from huggingface_hub import HfApi
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T)
tot_all = tot_cur = 0
for kind, lister in (('model', api.list_models), ('dataset', api.list_datasets)):
    for it in lister(author='kaledgmal'):
        info = api.repo_info(it.id, repo_type=kind)
        if not info.private: continue
        try: files = list(api.list_lfs_files(it.id, repo_type=kind))
        except Exception as e: print(it.id, 'تعذّر', repr(e)[:100], flush=True); continue
        by = collections.defaultdict(list)
        for f in files: by[f.filename].append(f)
        allsz = sum(f.size for f in files); cur = sum(max(v, key=lambda f: str(f.pushed_at)).size for v in by.values())
        tot_all += allsz; tot_cur += cur
        print('%-40s كلي %.2f GB | الحالي %.2f GB | قديم %.2f GB | نسخ %d لملفات %d' % (it.id, allsz / 1e9, cur / 1e9, (allsz - cur) / 1e9, len(files), len(by)), flush=True)
        for fn, v in sorted(by.items(), key=lambda kv: -sum(f.size for f in kv[1]))[:2]:
            print('     ', fn, 'نسخ', len(v), 'حجم كلي %.2f GB' % (sum(f.size for f in v) / 1e9), flush=True)
print('المجموع الخاص (LFS): كلي %.2f GB | الحالي %.2f GB | قديم قابل للاستعادة %.2f GB' % (tot_all / 1e9, tot_cur / 1e9, (tot_all - tot_cur) / 1e9), flush=True)
