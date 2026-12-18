# فحص حقيقي لمسار الرفع قبل أي تدريب: يستدعي Uploader.preflight() على مستودع L3r الفعلي (ملف عشوائي ١٠٫٥ ميغابايت) ويطبع النتيجة.
import os, sys
sys.path.insert(0, 'tools/lm')
from huggingface_hub import HfApi
from hf_io import Uploader
api = HfApi(token=os.environ.get('HF_TOKEN'))
up = Uploader(api, 'kaledgmal/nawa-L3r')
ok = up.preflight()
print('preflight', 'نجح' if ok else 'فشل', flush=True)
try: api.delete_file('.preflight', repo_id='kaledgmal/nawa-L3r', token=os.environ.get('HF_TOKEN')); print('نُظّف .preflight')
except Exception as e: print('تنظيف:', repr(e)[:120])
