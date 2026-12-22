# يبني أمثلة «حال الراوي» و«أقوال النقاد» من narrators.jsonl ويرفعها إلى المستودع الخاص فقط.
import os, sys, json, subprocess
from huggingface_hub import hf_hub_download, HfApi
T = os.environ.get('HF_TOKEN'); R = 'kaledgmal/nawa-books-private'; a = HfApi(token=T)
if not a.dataset_info(R).private: print('المستودع عام؛ لا عمل'); sys.exit(3)
src = hf_hub_download('AuthenticIlm/Shamela4_Full_DB', '_meta/narrators.jsonl', repo_type='dataset', token=T)
print('حجم narrators.jsonl', os.path.getsize(src), flush=True)
os.makedirs('/tmp/n', exist_ok=True)
r = subprocess.run([sys.executable, 'tools/lm/narrators_build.py', src, '/tmp/n/narrators_sft.jsonl', '/tmp/n/narrators_sft_held.jsonl'], capture_output=True, text=True); print(r.stdout, r.stderr[-800:], flush=True)
if r.returncode: sys.exit(r.returncode)
rows = [json.loads(l) for l in open('/tmp/n/narrators_sft.jsonl', encoding='utf8')]
L = sorted(len(x['text'].split()) for x in rows); print('كلمات المثال: وسيط', L[len(L) // 2], 'ع٩٠', L[int(len(L) * .9)], 'أقصى', L[-1], flush=True)
for t in ('rawi_hukm', 'rawi_jarh'):
    x = next(x for x in rows if x['task'] == t); print('--- عيّنة', t); print(x['text'][:900], flush=True)
for f in ('narrators_sft.jsonl', 'narrators_sft_held.jsonl'):
    a.upload_file(path_or_fileobj='/tmp/n/' + f, path_in_repo='narrators/' + f, repo_id=R, repo_type='dataset'); print('رُفع', f, os.path.getsize('/tmp/n/' + f), flush=True)
