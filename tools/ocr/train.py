# تدريب قارئ الأسطر من الصفر على أسطر مرسومة من نصوصنا. المتغيرات: TEXT (ملف أسطر UTF-8؛ بلا ملف = نص تجريبي صغير)، OUT، STEPS، MB، D، L، H، FF، LR، EVAL_EVERY، EVAL_N، MINUTES، NUM_WORKERS، HFREPO (رفع اختياري).
# القياس على أسطر محجوزة بالنص (md5) وبخط محجوز لا يراه التدريب، فلا يُقاس الحفظ.
import os, sys, json, time, math, random, hashlib, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, torch
import atomic as A, render as Rn, data as D, model as M
E = lambda k, d: os.environ.get(k) or d
STEPS = int(E('STEPS', '300')); MB = int(E('MB', '32')); LR = float(E('LR', '5e-4')); EVAL_EVERY = int(E('EVAL_EVERY', '100')); EVAL_N = int(E('EVAL_N', '120')); MINUTES = float(E('MINUTES', '0'))
OUT = E('OUT', '/tmp/ocr_out'); os.makedirs(OUT, exist_ok=True); NW = int(E('NUM_WORKERS', '2'))
cfg = dict(d=int(E('D', '384')), L=int(E('L', '6')), H=int(E('H', '6')), ff=int(E('FF', '1536')))
dev = 'cuda' if torch.cuda.is_available() else 'cpu'; torch.manual_seed(1)
lines = [l.strip() for l in open(os.environ['TEXT'], encoding='utf-8')] if os.environ.get('TEXT') else D.builtin_lines()
lines = [l for l in lines if len(l) >= 8]
held = lambda l: int(hashlib.md5(l.encode()).hexdigest(), 16) % 20 == 0
tr_lines = [l for l in lines if not held(l)]; ev_lines = [l for l in lines if held(l)] or lines[:20]
fonts = Rn.discover_fonts(); assert fonts, 'لا خطوط عربية (OCR_FONTS أو fc-list)'
ev_fonts = fonts[-1:] if len(fonts) >= 3 else fonts; tr_fonts = fonts[:-1] if len(fonts) >= 3 else fonts
print('أسطر تدريب', len(tr_lines), 'محجوزة', len(ev_lines), '| خطوط تدريب', len(tr_fonts), 'خط محجوز', [os.path.basename(f) for f in ev_fonts], '| جهاز', dev, flush=True)
class DS(torch.utils.data.IterableDataset):
    def __iter__(s):
        w = torch.utils.data.get_worker_info(); return D.sample(tr_lines, tr_fonts, 1000 * (w.id + 1 if w else 0) + random.randint(0, 10 ** 6))
def collate(b):
    W = max(x[0].shape[1] for x in b); X = torch.zeros(len(b), 1, 64, W); lens = []; tg = []; tl = []
    for i, (img, ids) in enumerate(b):
        X[i, 0, :, :img.shape[1]] = torch.from_numpy(1.0 - img.astype(np.float32) / 255.0); lens.append(img.shape[1] // 4); tg += ids; tl.append(len(ids))
    return X, torch.tensor(lens), torch.tensor(tg), torch.tensor(tl)
dl = torch.utils.data.DataLoader(DS(), batch_size=MB, collate_fn=collate, num_workers=NW, prefetch_factor=4 if NW else None, persistent_workers=bool(NW))
ev = []; g = D.sample(ev_lines, ev_fonts, 777)
while len(ev) < EVAL_N: ev.append(next(g))
model = M.LineReader(len(A.CHARS), **cfg).to(dev); print('معاملات', M.nparams(model), 'فئات', len(A.CHARS), cfg, flush=True)
opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01); WARM = max(1, min(500, STEPS // 10))
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / WARM) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * min(1, s / max(1, STEPS))))))
use_amp = dev == 'cuda'; scaler = torch.amp.GradScaler('cuda', enabled=use_amp)
def lev(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        c = [i]
        for j, y in enumerate(b, 1): c.append(min(p[j] + 1, c[-1] + 1, p[j - 1] + (x != y)))
        p = c
    return p[-1]
STRIP = re.compile('[\u064b-\u0652\u0670]')
@torch.no_grad()
def evaluate():
    model.eval(); es = ns = eb = nb = ex = 0
    for i in range(0, len(ev), 32):
        X, lens, tg, tl = collate(ev[i:i + 32]); out = model(X.to(dev), lens.to(dev)); hyp = M.greedy(out, lens); off = 0
        for h, n in zip(hyp, tl.tolist()):
            ref = A.decode_ids(tg[off:off + n].tolist()); off += n; pred = A.decode_ids(h)
            es += lev(pred, ref); ns += len(ref); rb, pb = STRIP.sub('', ref), STRIP.sub('', pred); eb += lev(pb, rb); nb += len(rb); ex += pred == ref
    model.train(); return dict(cer_strict=round(es / max(1, ns), 4), cer_base=round(eb / max(1, nb), 4), exact=round(ex / len(ev), 3))
t0 = time.time(); step = 0; ema = None; best = 9.0; hist = []; model.train()
for X, lens, tg, tl in dl:
    X, lens = X.to(dev), lens.to(dev)
    with torch.autocast(dev, dtype=torch.float16, enabled=use_amp): out = model(X, lens)
    loss = M.ctc_loss(out, lens, tg, tl)
    if not torch.isfinite(loss): print('خسارة غير منتهية، تخطٍّ', flush=True); opt.zero_grad(set_to_none=True); step += 1; continue
    opt.zero_grad(set_to_none=True); scaler.scale(loss).backward(); scaler.unscale_(opt); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); scaler.step(opt); scaler.update(); sched.step(); step += 1
    ema = float(loss) if ema is None else 0.98 * ema + 0.02 * float(loss)
    if step % 20 == 0: print(f'خطوة {step} خسارة {ema:.3f} {(time.time() - t0) / step:.2f}ث/خطوة', flush=True)
    stop = step >= STEPS or (MINUTES and (time.time() - t0) / 60 > MINUTES)
    if step % EVAL_EVERY == 0 or stop:
        r = evaluate(); r['step'] = step; r['loss'] = round(ema, 4); hist.append(r); print('تقييم', json.dumps(r), flush=True)
        if r['cer_strict'] < best: best = r['cer_strict']; torch.save(dict(cfg=cfg, sd=model.state_dict(), chars=A.CHARS, step=step, eval=r), OUT + '/best.pt')
    if stop: break
res = dict(params=M.nparams(model), steps=step, secs=round(time.time() - t0), hist=hist, best_cer_strict=best, cfg=cfg)
json.dump(res, open(OUT + '/result.json', 'w'), ensure_ascii=False); print('نتيجة OCR', json.dumps(res, ensure_ascii=False), flush=True)
