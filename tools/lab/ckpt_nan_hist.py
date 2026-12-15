# تاريخ nawa-L3: لكل إيداع يمسّ nawa_lm.json أو status.json اطبع الخطوة وخسارة التحقق (ملفات صغيرة)، لتحديد أول إيداع تالف.
import os, json, tempfile, shutil
from huggingface_hub import HfApi, hf_hub_download
T = os.environ.get('HF_TOKEN'); api = HfApi(token=T); repo = 'kaledgmal/nawa-L3'
cs = api.list_repo_commits(repo); print('إيداعات:', len(cs))
seen = set()
for c in reversed(cs):
    d = tempfile.mkdtemp()
    for name in ('nawa_lm.json', 'status.json'):
        try:
            p = hf_hub_download(repo, name, revision=c.commit_id, token=T, local_dir=d); j = json.load(open(p))
            key = (name, j.get('step'), str(j.get('val_loss')))
            if key in seen: continue
            seen.add(key); print(str(c.created_at)[:16], c.commit_id[:8], name, 'step', j.get('step'), 'val', j.get('val_loss'), 'vocab', j.get('vocab'), 'cfg_lr', (j.get('cfg') or j).get('lr'), flush=True)
        except Exception: pass
    shutil.rmtree(d, ignore_errors=True)
