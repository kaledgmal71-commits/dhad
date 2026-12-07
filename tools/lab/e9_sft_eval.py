# التجربة ٩ (داخل train.py بمتغير LAB): تقييم الضبط المسنود على المحجوز؛ يطبع «نتيجة التجربة ٩ {...}» ليقرأها المناوب.
# المتاح من train.py: model, tok, dev, torch, F, CFG, EOS, OUT, HF_TOKEN. لا تدريب ولا حفظ أوزان في هذا الوضع.
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(os.environ['LAB'])), '..', 'lm'))
from sft_data import eval_heldout
from huggingface_hub import hf_hub_download
sp = hf_hub_download(os.environ.get('SFT_REPO', 'kaledgmal/nawa-sft'), 'sft.jsonl', repo_type='dataset', token=HF_TOKEN, local_dir=OUT + '/sft')
rows = []
for ln in open(sp, encoding='utf8'):
    try: rows.append(json.loads(ln))
    except Exception: pass
MAXNEW = 80
@torch.no_grad()
def gen_ans(prompt):
    ids = tok.encode(prompt).ids
    if len(ids) > CFG['T'] - MAXNEW - 2: return ''
    x = torch.tensor([ids], device=dev); model.eval(); out = []
    for _ in range(MAXNEW):
        lg, _ = model(x[:, -CFG['T']:]); nx = int(lg[0, -1].argmax())
        if nx == EOS: break
        out.append(nx); x = torch.cat([x, torch.tensor([[nx]], device=dev)], 1)
    return tok.decode(out).strip()
res = eval_heldout(gen_ans, rows, int(os.environ.get('SFT_EVAL_N') or 300))
print('نتيجة التجربة ٩', json.dumps(res, ensure_ascii=False), flush=True)
