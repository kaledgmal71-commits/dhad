# يرفع مجزّئ L2 إلى nawa-L3r (التدريب لم يرفعه فكان تقييم L3 يفشل بخروج ٥) ثم يتحقق بإعادة التنزيل.
import os, hashlib
from huggingface_hub import HfApi, hf_hub_download as H
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T)
src = H('kaledgmal/nawa-L2', 'tokenizer.json', token=T)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
api.upload_file(path_or_fileobj=src, path_in_repo='tokenizer.json', repo_id='kaledgmal/nawa-L3r', repo_type='model', commit_message='tokenizer.json من L2 (يخصّ أوزان L3r)')
dst = H('kaledgmal/nawa-L3r', 'tokenizer.json', token=T, force_download=True)
print('sha L2', sha(src)[:16], '| sha L3r', sha(dst)[:16], '| مطابق', sha(src) == sha(dst), flush=True)
