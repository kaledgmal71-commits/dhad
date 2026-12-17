# يقيس ما يشغله كل مستودع لحساب kaledgmal على Hugging Face (نماذج وبيانات، خاص/عام) لتحديد سبب «Private storage limit reached» دون حذف شيء.
import os
from huggingface_hub import HfApi
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T)
who = api.whoami(); print('الحساب', who.get('name'), '| الخطة', who.get('plan'), '| isPro', who.get('isPro'), flush=True)
rows = []
for kind in ('model', 'dataset', 'space'):
    try: items = list(api.list_models(author='kaledgmal') if kind == 'model' else api.list_datasets(author='kaledgmal') if kind == 'dataset' else api.list_spaces(author='kaledgmal'))
    except Exception as e: print('تعذّر', kind, repr(e)[:120]); continue
    for it in items:
        try:
            info = api.repo_info(it.id, repo_type=kind, files_metadata=True)
            sz = sum((s.size or 0) for s in info.siblings); n = len(info.siblings)
            big = sorted(((s.size or 0, s.rfilename) for s in info.siblings), reverse=True)[:3]
            rows.append((sz, kind, it.id, bool(info.private), n, big))
        except Exception as e: rows.append((0, kind, it.id, None, 0, [repr(e)[:80]]))
tot_priv = tot_pub = 0
for sz, kind, rid, priv, n, big in sorted(rows, reverse=True):
    if priv: tot_priv += sz
    else: tot_pub += sz
    print('%8.2f GB | %-7s | %-7s | %-45s | ملفات %d | أكبرها %s' % (sz / 1e9, kind, 'خاص' if priv else 'عام', rid, n, [(round(b[0] / 1e6), b[1]) for b in big if isinstance(b, tuple)]), flush=True)
print('المجموع الخاص %.2f GB | العام %.2f GB' % (tot_priv / 1e9, tot_pub / 1e9), flush=True)
