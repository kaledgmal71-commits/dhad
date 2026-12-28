# التجربة ١٠ (داخل train.py بمتغير LAB): نفس المحجوز في التجربة ٩ بتوليدين: حرّ (greedy) ومقيَّد بالنسخ (tools/lm/copy_decode.py).
# تقيس: الأمانة (faithful) في الحالتين، ثم الصواب الفعلي حتى لا يكون الاقتباس أمينًا لكنه من موضع آخر:
#   locate: key_hit = السؤال مقتبَس داخل الاقتباس المولَّد؛ continue: first5 = أول خمس كلمات تطابق المرجع، وtail_f1 = تداخل الكلمات.
# المتاح من train.py: model, tok, dev, torch, CFG, EOS, OUT, HF_TOKEN.
import json, os, re, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(os.environ['LAB'])), '..', 'lm'))
from sft_data import split_text, is_heldout, judge, sources_of, QTAG, ATAG
import copy_decode as CD
from huggingface_hub import hf_hub_download
sp = hf_hub_download(os.environ.get('SFT_REPO', 'kaledgmal/nawa-sft'), 'sft.jsonl', repo_type='dataset', token=HF_TOKEN, local_dir=OUT + '/sft')
rows = []
for ln in open(sp, encoding='utf8'):
    try: rows.append(json.loads(ln))
    except Exception: pass
MAXNEW = 80; N = int(os.environ.get('SFT_EVAL_N') or 200)
END = set()
for t in range(len(tok.get_vocab())):
    s = tok.decode([t]).strip()
    if s.startswith('»') or s.startswith('—'): END.add(t)
END.add(EOS)
@torch.no_grad()
def logits_last(ids):
    x = torch.tensor([ids[-CFG['T']:]], device=dev); model.eval(); lg, _ = model(x); return lg[0, -1]
def topk_fn(ids, k): return torch.topk(logits_last(ids), k).indices.tolist()
@torch.no_grad()
def gen_raw(ids):
    out = []; cur = list(ids)
    for _ in range(MAXNEW):
        nx = int(logits_last(cur).argmax())
        if nx == EOS: break
        out.append(nx); cur.append(nx)
    return tok.decode(out).strip()
def f1(a, b):
    a, b = a.split(), b.split()
    if not a or not b: return 0.0
    c = sum(min(a.count(w), b.count(w)) for w in set(a)); p, r = c / len(a), c / len(b)
    return 0.0 if c == 0 else 2 * p * r / (p + r)
OPEN = tok.encode('«').ids
acc = {}; t0 = time.time(); done = 0
for r in rows:
    pr, an = split_text(r['text'])
    if not is_heldout(pr): continue
    ids = tok.encode(pr).ids
    if len(ids) > CFG['T'] - MAXNEW - 2: continue
    task = r['task']; q = pr.split('\n' + QTAG + '\n', 1)[1].split('\n' + ATAG + '\n')[0]
    raw = gen_raw(ids)
    con = CD.answer(raw, q, topk_fn, ids, lambda x: tok.decode(x), sorted(sources_of(pr).items()), lambda t: t in END, open_ids=(OPEN if task == 'locate' else ()))
    jr, jc = judge(task, pr, an, raw), judge(task, pr, an, con)
    m = acc.setdefault(task, dict(n=0, raw_faithful=0, con_faithful=0, con_source_ok=0, con_responded=0, con_abstained=0, key_hit=0, first5=0, tail_f1=0.0))
    m['n'] += 1; m['raw_faithful'] += jr['faithful']; m['con_faithful'] += jc['faithful']; m['con_source_ok'] += jc['source_ok']; m['con_responded'] += jc['responded']; m['con_abstained'] += jc['abstained']
    body = re.sub(r'\s*—\s*\[\d+\]\s*$', '', con).strip('«» ')
    if task == 'locate':
        key = re.search(r'«([^»]+)»', q); m['key_hit'] += int(bool(key) and CD.ws(key.group(1)) in CD.ws(body))
    elif task == 'continue':
        gold = re.sub(r'\s*—\s*\[\d+\]\s*$', '', an).strip(); m['first5'] += int(CD.ws(body).split()[:5] == gold.split()[:5]); m['tail_f1'] += f1(body, gold)
    done += 1
    if done % 25 == 0: print('...', done, 'عنصر', round(time.time() - t0), 'ث', flush=True)
    if done >= N: break
res = {}
for t, m in acc.items():
    n = m['n']; res[t] = {k: (n if k == 'n' else round(v / n, 4)) for k, v in m.items()}
tot = sum(m['n'] for m in acc.values())
if tot:   # مجموع الأصناف: هو ما يقرؤه المناوب بوّابةً (المقيَّد هو المنتَج الذي سيُخدَم، والحرّ للمقارنة)
    sm = lambda k: round(sum(m[k] for m in acc.values()) / tot, 4)
    res['all'] = dict(n=tot, faithful=sm('con_faithful'), responded=sm('con_responded'), source_ok=sm('con_source_ok'), abstained=sm('con_abstained'), raw_faithful=sm('raw_faithful'))
print('نتيجة التجربة ١٠', json.dumps(res, ensure_ascii=False), flush=True)
