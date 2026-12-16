# يرفع مجزّئ L1 إلى مستودع L2 (القياس أثبت أن أوزان L2 تخصّه: خسارة ٥٫٧٤ مقابل ٨٫٥٦ بمجزّئ lm-base) ثم يتحقق بإعادة التنزيل.
import os, hashlib
from huggingface_hub import HfApi, hf_hub_download as H
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T)
src = H('kaledgmal/nawa-L1', 'tokenizer.json', token=T)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
api.upload_file(path_or_fileobj=src, path_in_repo='tokenizer.json', repo_id='kaledgmal/nawa-L2', repo_type='model', commit_message='tokenizer.json من L1 (يخصّ أوزان L2؛ ثبت بقياس الخسارة)')
dst = H('kaledgmal/nawa-L2', 'tokenizer.json', token=T, force_download=True)
print('sha L1', sha(src)[:16], '| sha L2', sha(dst)[:16], '| مطابق', sha(src) == sha(dst), flush=True)
