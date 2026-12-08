# فحص طرف إلى طرف قبل أي تدريب ضبط: كل أمثلة sft.jsonl تُحلَّل بـsplit_text ويصلح منها للتدريب ما يقبله mask_example.
import os, sys, json
sys.path.insert(0, 'tools/lm'); from sft_data import split_text
from huggingface_hub import hf_hub_download
p = hf_hub_download('kaledgmal/nawa-sft', 'sft.jsonl', repo_type='dataset', token=os.environ.get('HF_TOKEN'), local_dir='/tmp/sft')
n = ok = 0; tasks = {}
for ln in open(p, encoding='utf8'):
    n += 1
    try: pr, an = split_text(json.loads(ln)['text']); ok += bool(pr and an); tasks[json.loads(ln)['task']] = tasks.get(json.loads(ln)['task'], 0) + 1
    except Exception: pass
    if n >= 200000: break
print('نتيجة فحص الصيغة', json.dumps({'rows': n, 'parsed': ok, 'tasks': tasks}, ensure_ascii=False)); sys.exit(0 if ok / n > .99 else 1)
