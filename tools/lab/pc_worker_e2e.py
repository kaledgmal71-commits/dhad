# تجربة العامل على مشغّل GitHub (بلا بطاقة): جولتان بخطوات قليلة تتحققان من: تنزيل الشيفرة، أوزان البداية، ضبط SFT، حفظ محلي بلا رفع، الاستئناف المحلي، تقرير الحال.
import os, sys, json, subprocess, shutil
H = '/tmp/pc-e2e'; shutil.rmtree(H, ignore_errors=True); os.makedirs(H)
job = json.load(open('tools/pc/job.json', encoding='utf-8')); job.update(hf_repo='kaledgmal/nawa-pc-e2e', squash_after_upload=False, chunk_hours=0.3, upload_every_h=999)
json.dump(job, open(H + '/job.json', 'w', encoding='utf-8'))
env = dict(os.environ, NAWA_PC_HOME=H + '/home', NAWA_PC_JOB=H + '/job.json', PYTHONIOENCODING='utf-8')
def steps():
    st = H + '/home/ckpt/status.json'
    return json.load(open(st)).get('step') if os.path.exists(st) else None
res = []
for n, ms in ((1, 3), (2, 6), (3, 9)):
    if n == 3: shutil.rmtree(H + '/home/ckpt', ignore_errors=True); print('مُسح القرص المحلي: يجب أن تُستعاد نقطة الحفظ من Hugging Face', flush=True)
    e = dict(env, NAWA_PC_MAXSTEPS=str(ms), **({'NAWA_PC_FORCE_UPLOAD': '1'} if n >= 2 else {}))
    r = subprocess.run([sys.executable, 'tools/pc/worker.py', '--once', '--allow-cpu', '--no-setup'], env=e)
    res.append((n, r.returncode, steps())); print('جولة', n, 'rc', r.returncode, 'خطوة بعدها', steps(), flush=True)
    for f in ('worker.log',):
        p = H + '/home/' + f
        if os.path.exists(p): print('==', f); print(''.join(open(p, encoding='utf-8').readlines()[-8:]))
tl = open(H + '/home/train.log', encoding='utf-8').read()
ok = [r[1] == 0 for r in res] == [True] * 3 and [r[2] for r in res] == [3, 6, 9] and 'استؤنفت' not in tl and tl.count('استئناف من الخطوة 3') == 1 and tl.count('استئناف من الخطوة 6') == 1
print('نتيجة العامل:', 'نجح' if ok else 'فشل', res, flush=True)
from huggingface_hub import HfApi
api = HfApi(token=os.environ['HF_TOKEN']); fs = api.list_repo_files('kaledgmal/nawa-pc-e2e'); print('ملفات المستودع التجريبي:', fs)
api.delete_repo('kaledgmal/nawa-pc-e2e'); print('حُذف المستودع التجريبي')
sys.exit(0 if ok else 1)
