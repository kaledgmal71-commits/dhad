# التجربة ١١ (داخل train.py بمتغير LAB): تقييم التخريج والحكم والعلة وحال الراوي وأقوال النقاد على المحجوز؛ يطبع «نتيجة التجربة ١١ {...}».
# بلا تدريب ولا حفظ. التوليد الحر الجشع حتى MAXNEW رمزًا؛ المقاييس في sft_data.eval_gen (مصادر، أرقام، نقّاد، كلمة الحكم).
# العتبات تُسجَّل بعد أول قياس لا قبله (docs/مقياس-التخريج.md).
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(os.environ['LAB'])), '..', 'lm'))
from sft_data import eval_gen
from huggingface_hub import hf_hub_download
rows = []
for fp in os.environ.get('TAKHRIJ_HELD', 'musnad/takhrij_sft_held.jsonl,narrators/narrators_sft_held.jsonl,discourse/discourse_sft_held.jsonl').split(','):
    sp = hf_hub_download(os.environ.get('TAKHRIJ_REPO', 'kaledgmal/nawa-books-private'), fp.strip(), repo_type='dataset', token=HF_TOKEN, local_dir=OUT + '/tk')
    for ln in open(sp, encoding='utf8'):
        try: rows.append(json.loads(ln))
        except Exception: pass
MAXNEW = int(os.environ.get('TAKHRIJ_MAXNEW') or 160)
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
res = eval_gen(gen_ans, rows, int(os.environ.get('TAKHRIJ_EVAL_N') or 100))
print('نتيجة التجربة ١١', json.dumps(res, ensure_ascii=False), flush=True)
