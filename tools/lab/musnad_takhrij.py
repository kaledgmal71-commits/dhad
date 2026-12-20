# يبني أمثلة التخريج (خرّج الحديث / ما حكمه وعلّته) من المسند المعلل ويرفعها إلى المستودع الخاص فقط.
import os, sys, json, gzip, subprocess, shutil, collections
from huggingface_hub import hf_hub_download, HfApi
T = os.environ.get('HF_TOKEN'); R = 'kaledgmal/nawa-books-private'; a = HfApi(token=T)
if not a.dataset_info(R).private: print('المستودع عام؛ لا عمل'); sys.exit(3)
pg = hf_hub_download(R, 'shamela4/musnad_musannaf_mualal_5251.pages.jsonl.gz', repo_type='dataset', token=T)
os.makedirs('/tmp/t', exist_ok=True)
with gzip.open(pg, 'rt', encoding='utf8') as f, open('/tmp/t/pages.jsonl', 'w', encoding='utf8') as g: shutil.copyfileobj(f, g)
r = subprocess.run([sys.executable, 'tools/lm/takhrij_build.py', '/tmp/t/pages.jsonl', '/tmp/t/takhrij_sft.jsonl', '/tmp/t/takhrij_sft_held.jsonl'], capture_output=True, text=True); print(r.stdout, r.stderr[-500:], flush=True)
if r.returncode: sys.exit(r.returncode)
rows = [json.loads(l) for l in open('/tmp/t/takhrij_sft.jsonl', encoding='utf8')]
L = [len(x['text'].split()) for x in rows]; L.sort(); print('كلمات المثال: وسيط', L[len(L) // 2], 'ع٩٠', L[int(len(L) * .9)], 'أقصى', L[-1], flush=True)
for t in ('takhrij', 'ilal'):
    x = next(x for x in rows if x['task'] == t); print('--- عيّنة', t); print(x['text'][:1500], flush=True)
for f in ('takhrij_sft.jsonl', 'takhrij_sft_held.jsonl'):
    a.upload_file(path_or_fileobj='/tmp/t/' + f, path_in_repo='musnad/' + f, repo_id=R, repo_type='dataset'); print('رُفع', f, os.path.getsize('/tmp/t/' + f), flush=True)
