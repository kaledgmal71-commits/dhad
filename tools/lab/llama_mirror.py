# يفحص وصول حساب HF_TOKEN إلى Llama-3.1-8B (مقفل) ثم ينسخه ملفًّا ملفًّا إلى مستودع خاص بنا، دون ملء القرص.
import os, sys, shutil
from huggingface_hub import HfApi, hf_hub_download
SRC = os.environ.get('SRC', 'meta-llama/Llama-3.1-8B'); DST = os.environ.get('DST', 'kaledgmal/llama-3.1-8b-base')
api = HfApi(token=os.environ['HF_TOKEN'])
print('الحساب:', api.whoami()['name'])
try:
    files = [f for f in api.list_repo_files(SRC) if not f.startswith('original/')]
    hf_hub_download(SRC, 'config.json', token=os.environ['HF_TOKEN'], local_dir='/tmp/probe')
    print('وصول مفتوح إلى', SRC, '— ملفات:', len(files))
except Exception as e:
    print('وصول مرفوض:', type(e).__name__, str(e)[:200]); sys.exit(2)
api.create_repo(DST, private=True, exist_ok=True)
done = set(api.list_repo_files(DST))
for f in files:
    if f in done: print('موجود', f); continue
    p = hf_hub_download(SRC, f, token=os.environ['HF_TOKEN'], local_dir='/tmp/llm')
    api.upload_file(path_or_fileobj=p, path_in_repo=f, repo_id=DST)
    os.remove(p); print('نُسخ', f, flush=True)
print('تم النسخ إلى', DST)
