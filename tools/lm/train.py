# تدريب نموذج لغة سببي صغير من الصفر على متن نواة (عربية وقرآن وسنة وتراث). الأوزان والمجزّئ ملك المشروع؛ PyTorch أداة حساب فقط.
# البيئة: DATA، OUT، PRESET (smoke|small|base)، HOURS (مدة هذا التشغيل)، MAX_STEPS (أفق الجدول)، HF_TOKEN، HF_REPO.
import sys, os, sys, json, math, time, random, glob
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from tokenizers import Tokenizer, models, trainers, pre_tokenizers, decoders
DATA = os.environ.get('DATA', '/kaggle/working/data'); OUT = os.environ.get('OUT', '/kaggle/working/ckpt'); os.makedirs(OUT, exist_ok=True)
PRESET = os.environ.get('PRESET', 'smoke'); HOURS = float(os.environ.get('HOURS', '1')); T0 = time.time()
HF_TOKEN = os.environ.get('HF_TOKEN', ''); HF_REPO = os.environ.get('HF_REPO', 'kaledgmal/nawa-lm')
CFG = {'smoke': dict(d=256, L=4, H=4, T=512, mb=16, acc=1, vocab=8000, lr=1e-3, steps=600),
       'small': dict(d=640, L=10, H=10, T=1024, mb=12, acc=3, vocab=24000, lr=6e-4, steps=30000),
       'base': dict(d=768, L=12, H=12, T=1024, mb=10, acc=4, vocab=32000, lr=5e-4, steps=60000)}[PRESET]
CFG['steps'] = int(os.environ.get('MAX_STEPS') or CFG['steps'])
CFG['mb'] = int(os.environ.get('MB') or CFG['mb']); CFG['acc'] = int(os.environ.get('ACC') or CFG['acc'])   # تكييف الذاكرة على بطاقة أصغر (لا يغيّر شكل النموذج فيبقى الاستئناف صالحًا)
dev = 'cuda' if torch.cuda.is_available() else 'cpu'; print('الجهاز', dev, torch.cuda.get_device_name(0) if dev == 'cuda' else '', flush=True)
api = None
if HF_TOKEN:
    from huggingface_hub import HfApi, hf_hub_download
    api = HfApi(token=HF_TOKEN); api.create_repo(HF_REPO, private=True, exist_ok=True)
HUB_LOCAL = os.environ.get('HUB_LOCAL')   # حارس الاختبار بلا شبكة: ملفات «المستودعات» من مجلد محلي (مستودع الأوزان الجاري لا يُقرأ منه فلا استئناف)
if HUB_LOCAL:
    def hf_hub_download(rp, fp, **k):
        p = os.path.join(HUB_LOCAL, fp)
        if rp == HF_REPO or not os.path.exists(p): raise FileNotFoundError(rp + '/' + fp)
        return p
def hf_get(name):
    try: return hf_hub_download(HF_REPO, name, token=HF_TOKEN, local_dir=OUT)
    except Exception: return None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hf_io import Uploader
SAVE_EVERY = int(os.environ.get('SAVE_EVERY') or 2700)   # ثوانٍ بين نقاط الحفظ الوسيطة (الحاسوب الشخصي يقصّرها فيكلّف الإيقاف للعب دقائق لا ساعة)
NO_UPLOAD = os.environ.get('NO_UPLOAD') == '1'   # جهاز شخصي: نقاط الحفظ محلية والعامل يرفعها دوريًّا (كل رفع نسخة LFS جديدة تُحسب من الحصة)
UP = Uploader(None if NO_UPLOAD else api, HF_REPO)   # يوقف التدريب بعد فشلين متتاليين لرفع ملف حرج ويفشل التشغيل إن لم تُرفع الأوزان (كان يُعدّ ناجحًا وتضيع الساعات)
def hf_put(path, name=None): return UP.put(path, name)
# ١) المجزّئ: يُستأنف من المستودع إن وُجد وإلا يُدرَّب من متننا (BPE بايتي)
EVAL_ONLY = os.path.basename(os.environ.get('LAB', '')) in ('e9_sft_eval.py', 'e10_constrained_eval.py', 'e11_takhrij_eval.py')   # تقييم بلا تدريب ولا حفظ
if not EVAL_ONLY and not UP.preflight(): print('حصة التخزين ممتلئة أو المستودع لا يقبل الرفع؛ يُرفض التدريب قبل أن يبدأ', flush=True); sys.exit(6)
SFT = os.environ.get('SFT') == '1'   # وضع الضبط: الخسارة على الجواب فقط من بيانات nawa-sft، بدءًا من أوزان INIT_REPO ومجزّئه
manifest = {} if SFT else json.load(open(DATA + '/manifest.json', encoding='utf8'))
def docs(name):
    buf = []
    for ln in open(f'{DATA}/{name}.txt', encoding='utf8'):
        if ln.strip(): buf.append(ln.rstrip('\n'))
        elif buf: yield '\n'.join(buf); buf = []
    if buf: yield '\n'.join(buf)
tp = hf_get('tokenizer.json') or (OUT + '/tokenizer.json' if os.path.exists(OUT + '/tokenizer.json') else None)
if not tp and os.environ.get('INIT_REPO'):
    try:
        _h = hf_hub_download if 'hf_hub_download' in globals() else __import__('huggingface_hub').hf_hub_download; tp = _h(os.environ['INIT_REPO'], 'tokenizer.json', token=HF_TOKEN, local_dir=OUT); print('مجزّئ من', os.environ['INIT_REPO'], flush=True)
        if not EVAL_ONLY: hf_put(tp)   # يخصّ مستودع المستوى فيكفي نفسه: بلا مجزّئ يفشل التقييم اللاحق (exit 5)
    except Exception as e: print('تعذّر مجزّئ البداية', e, flush=True)
if not tp and SFT: print('وضع الضبط بلا مجزّئ البداية (INIT_REPO بلا tokenizer.json): يُرفض؛ كان يُنتج نموذج بايتات (مفردات ٢٥٨) من الصفر بدل الضبط', flush=True); sys.exit(5)
if tp: tok = Tokenizer.from_file(tp); print('مجزّئ مستأنف', tok.get_vocab_size(), flush=True)
else:
    tok = Tokenizer(models.BPE()); tok.decoder = decoders.ByteLevel()
    if os.environ.get('TOK_WORDSPLIT') == '1':   # للنص المشكول: تعبير GPT-2 الافتراضي لا يعدّ الحركات (\p{M}) حروفًا فيقسم الكلمة عند كل حركة (قيس: ١٫٤١ رمز/حرف بدل ٠٫٤٧، التجربة ١٢)
        from tokenizers import Regex
        _W = "[\\p{L}\\p{M}\\x{E000}-\\x{F8FF}]"
        tok.pre_tokenizer = pre_tokenizers.Sequence([pre_tokenizers.Split(Regex(" ?" + _W + "+| ?\\p{N}+| ?[^\\s\\p{L}\\p{M}\\p{N}\\x{E000}-\\x{F8FF}]+|\\s+(?!\\S)|\\s+"), 'isolated'), pre_tokenizers.ByteLevel(add_prefix_space=False, use_regex=False)])
    else: tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    def sample():
        rnd = random.Random(1); n = 0
        for name in manifest:
            for i, d in enumerate(docs(name)):
                if rnd.random() < float(os.environ.get('TOK_FRAC', '0.15')): yield d[:4000]; n += 1
    tok.train_from_iterator(sample(), trainers.BpeTrainer(vocab_size=CFG['vocab'], special_tokens=['<pad>', '<eos>'], initial_alphabet=pre_tokenizers.ByteLevel.alphabet(), show_progress=False))
    tok.save(OUT + '/tokenizer.json'); hf_put(OUT + '/tokenizer.json')
V = tok.get_vocab_size(); EOS = tok.token_to_id('<eos>'); print('المفردات', V, 'زمن', int(time.time() - T0), flush=True)
# ٢) وضع الضبط: أمثلة (سياق + جواب) من nawa-sft؛ الخسارة على الجواب فقط، والمحجوز للتحقق بالتجزئة
if SFT:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from sft_data import split_text, mask_example
    assert tp, 'الضبط يحتاج مجزّئًا من INIT_REPO'
    sp = hf_hub_download(os.environ.get('SFT_REPO', 'kaledgmal/nawa-sft'), 'sft.jsonl', repo_type='dataset', token=HF_TOKEN, local_dir=OUT + '/sft')
    train, val, kept, drop = [], [], 0, 0
    import zlib
    for ln in open(sp, encoding='utf8'):
        try: pr, an = split_text(json.loads(ln)['text'])
        except Exception: continue
        ex = mask_example(tok.encode(pr).ids, tok.encode(an).ids, EOS, CFG['T'])
        if ex is None: drop += 1; continue
        (val if zlib.crc32(pr[-80:].encode()) % 100 == 0 else train).append(ex); kept += 1
        if kept >= (3000 if EVAL_ONLY else int(os.environ.get('SFT_MAX') or 400000)): break
    if not EVAL_ONLY:   # أمثلة التخريج وضبط المسند المسنود (مستودع خاص)؛ SFT_EXTRA فارغ صراحةً يعطّلها
        from sft_data import extra_rows, DEFAULT_EXTRA
        n0 = len(train)
        for r in extra_rows(os.environ.get('SFT_EXTRA', DEFAULT_EXTRA), lambda rp, fp: hf_hub_download(rp, fp, repo_type='dataset', token=HF_TOKEN, local_dir=OUT + '/sft_extra')):
            pr, an = split_text(r['text']); ex = mask_example(tok.encode(pr).ids, tok.encode(an).ids, EOS, CFG['T'])
            if ex is None: drop += 1; continue
            (val if zlib.crc32(pr[-80:].encode()) % 100 == 0 else train).append(ex); kept += 1
        print('أمثلة إضافية دخلت التدريب', len(train) - n0, flush=True)
    assert train, 'لا أمثلة ضبط: صيغة sft.jsonl لا تطابق sft_data (المطلوب {task, shard, text} من sft_build.py؛ أعد تشغيل sft-build.yml)'
    val = val or train[:64]
    print('أمثلة الضبط', len(train), 'تحقق', len(val), 'مُسقَط لطوله', drop, flush=True)
else:
    # ٢) ترميز المتن إلى مصفوفة uint16 (الحديث/القرآن يُكرَّران وفق rep)
    import zlib
    tr, va = [], []
    for name, meta in manifest.items():
        loc = []; batch = []; chars = 0; n_tok = 0
        def flush_batch():
            global n_tok
            for j, ids in enumerate(tok.encode_batch(batch)):
                a = np.array(ids.ids + [EOS], dtype=np.uint16); n_tok += len(a)
                (va if (zlib.crc32(batch[j][:60].encode()) % 200 == 0) else loc).append(a)
        for d in docs(name):
            for i in range(0, len(d), 200000):   # يحدّ الذاكرة: لا وثيقة ترمَّز دفعة واحدة فوق ٢٠٠ ألف حرف
                batch.append(d[i:i + 200000]); chars += len(batch[-1])
            if chars > 8_000_000: flush_batch(); batch = []; chars = 0
        if batch: flush_batch()
        meta['tokens'] = n_tok; tr.extend(loc * max(1, int(meta.get('rep', 1)))); print(f"{name}: {n_tok/1e6:.1f}M رمز × {meta.get('rep', 1)}", flush=True)
    train = np.concatenate(tr); val = np.concatenate(va) if va else train[:100000]
    print('رموز التدريب', len(train), 'تحقق', len(val), flush=True)
    del tr, va
    json.dump(manifest, open(OUT + '/manifest.json', 'w', encoding='utf8'), ensure_ascii=False, indent=1)
# المصادر الأعلى وزنًا (الحديث، القرآن) مكرَّرة في المتن وفق rep
rng = np.random.default_rng(0)
def sft_batch(exs, B, T):
    sel = [exs[i] for i in rng.integers(0, len(exs), size=B)]; m = max(len(e[0]) for e in sel)
    x = np.zeros((B, m), dtype=np.int64); y = np.full((B, m), -100, dtype=np.int64)
    for i, (xi, yi) in enumerate(sel): x[i, :len(xi)] = xi; y[i, :len(yi)] = yi
    return torch.from_numpy(x).to(dev), torch.from_numpy(y).to(dev)
def batch_of(arr, B, T):
    if SFT: return sft_batch(arr, B, T)
    ix = rng.integers(0, len(arr) - T - 1, size=B)
    x = np.stack([arr[i:i + T] for i in ix]).astype(np.int64); y = np.stack([arr[i + 1:i + T + 1] for i in ix]).astype(np.int64)
    return torch.from_numpy(x).to(dev), torch.from_numpy(y).to(dev)
# ٣) النموذج: RMSNorm + RoPE + SwiGLU + انتباه سببي، أوزان الإدخال والإخراج مشتركة
class RMS(nn.Module):
    def __init__(s, d): super().__init__(); s.w = nn.Parameter(torch.ones(d))
    def forward(s, x): return x * torch.rsqrt(x.float().pow(2).mean(-1, keepdim=True) + 1e-6).to(x.dtype) * s.w
def rope_cache(T, hd, dev):
    inv = 1.0 / (10000 ** (torch.arange(0, hd, 2, device=dev).float() / hd)); t = torch.arange(T, device=dev).float()
    f = torch.outer(t, inv); return f.cos(), f.sin()
def rope(x, cos, sin):
    x1, x2 = x[..., ::2], x[..., 1::2]; o = torch.stack((x1 * cos - x2 * sin, x1 * sin + x2 * cos), -1); return o.flatten(-2).to(x.dtype)
class Block(nn.Module):
    def __init__(s, d, H):
        super().__init__(); s.H = H; s.n1 = RMS(d); s.n2 = RMS(d); s.qkv = nn.Linear(d, 3 * d, bias=False); s.o = nn.Linear(d, d, bias=False)
        h = int(8 * d / 3 / 64) * 64; s.g = nn.Linear(d, h, bias=False); s.u = nn.Linear(d, h, bias=False); s.dn = nn.Linear(h, d, bias=False)
    def forward(s, x, cos, sin):
        B, T, D = x.shape; q, k, v = s.qkv(s.n1(x)).view(B, T, 3, s.H, D // s.H).permute(2, 0, 3, 1, 4)
        q, k = rope(q, cos[:T], sin[:T]), rope(k, cos[:T], sin[:T])
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True).transpose(1, 2).reshape(B, T, D)
        x = x + s.o(a); h = s.n2(x); return x + s.dn(F.silu(s.g(h)) * s.u(h))
class GPT(nn.Module):
    def __init__(s, c):
        super().__init__(); s.c = c; s.emb = nn.Embedding(V, c['d']); s.blocks = nn.ModuleList(Block(c['d'], c['H']) for _ in range(c['L'])); s.nf = RMS(c['d'])
        s.register_buffer('cos', rope_cache(c['T'], c['d'] // c['H'], 'cpu')[0], persistent=False); s.register_buffer('sin', rope_cache(c['T'], c['d'] // c['H'], 'cpu')[1], persistent=False)
        s.apply(s._init)
        for b in s.blocks: nn.init.normal_(b.o.weight, 0, 0.02 / math.sqrt(2 * c['L'])); nn.init.normal_(b.dn.weight, 0, 0.02 / math.sqrt(2 * c['L']))
    def _init(s, m):
        if isinstance(m, (nn.Linear, nn.Embedding)): nn.init.normal_(m.weight, 0, 0.02)
    def forward(s, x, y=None):
        h = s.emb(x)
        for b in s.blocks: h = b(h, s.cos, s.sin)
        lg = F.linear(s.nf(h), s.emb.weight)
        return lg, (F.cross_entropy(lg.float().view(-1, V), y.view(-1), ignore_index=-100) if y is not None else None)
from nan_guard import Guard, ema_update, finite
model = GPT(CFG).to(dev); npar = sum(p.numel() for p in model.parameters()); print(f"المعاملات {npar/1e6:.1f}M", flush=True)
def params_finite(): return all(bool(torch.isfinite(p).all()) for p in model.parameters())
dec = [p for n, p in model.named_parameters() if p.dim() >= 2]; nod = [p for n, p in model.named_parameters() if p.dim() < 2]
opt = torch.optim.AdamW([{'params': dec, 'weight_decay': 0.1}, {'params': nod, 'weight_decay': 0.0}], lr=CFG['lr'], betas=(0.9, 0.95), fused=(dev == 'cuda'))
if os.environ.get('MUON') == '1':   # Muon (تعامد نيوتن–شولتس) لمصفوفات الطبقات، وAdamW لبقية المعاملات؛ أثره المقيس −0.119 في التجربة ٤
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lm')); sys.path.insert(0, '/kaggle/working/dhad/tools/lm')
    from arch_v2 import Muon
    mats = [p for n, p in model.named_parameters() if p.dim() == 2 and 'emb' not in n]; rest = [p for n, p in model.named_parameters() if not (p.dim() == 2 and 'emb' not in n)]
    class Multi:
        def __init__(s, opts): s.opts = opts; s.param_groups = [g for o in opts for g in o.param_groups]
        def step(s):
            for o in s.opts: o.step()
        def zero_grad(s, set_to_none=True):
            for o in s.opts: o.zero_grad(set_to_none=set_to_none)
        def state_dict(s): return {'multi': [o.state_dict() for o in s.opts]}
        def load_state_dict(s, d):
            for o, sd in zip(s.opts, d['multi']): o.load_state_dict(sd)
    om = Muon(mats, lr=0.02); oa = torch.optim.AdamW(rest, lr=CFG['lr'], betas=(0.9, 0.95), weight_decay=0.0)
    for g in om.param_groups: g['scale'] = 0.02 / CFG['lr']
    opt = Multi([om, oa]); print('المحسّن: Muon + AdamW', flush=True)
scaler = torch.amp.GradScaler(enabled=(dev == 'cuda')); step = 0
INIT_REPO = os.environ.get('INIT_REPO', '')
last = (None if NO_UPLOAD else hf_get('last.pt')) or (OUT + '/last.pt' if os.path.exists(OUT + '/last.pt') else None)
if not last and INIT_REPO:   # ضبط: أوزان النموذج الأساسي فقط (بلا حالة المحسّن)، ثم تدريب جديد من الخطوة صفر بمعدل أخفض
    try:
        ip = hf_hub_download(INIT_REPO, 'last.pt', token=HF_TOKEN, local_dir=OUT + '/init'); ick = torch.load(ip, map_location=dev)
        model.load_state_dict(ick['model'])
        if not params_finite(): print('أوزان البداية', INIT_REPO, 'غير متناهية (NaN)؛ يُرفض التدريب منها', flush=True); sys.exit(4)
        CFG['lr'] *= float(os.environ.get('INIT_LR_SCALE') or 0.3); print('بدء من أوزان', INIT_REPO, 'خطوة', ick['step'], 'lr', CFG['lr'], flush=True)
    except Exception as e: print('تعذّر تحميل أوزان البداية', INIT_REPO, repr(e)[:200], '— يُرفض التدريب من الصفر بدلًا من الضبط', flush=True); sys.exit(5)
if last:
    ck = torch.load(last, map_location=dev)
    SHAPE = [k for k in CFG if k not in ('steps', 'lr', 'mb', 'acc')]
    if all(ck.get('cfg', {}).get(k) == CFG[k] for k in SHAPE):
        model.load_state_dict(ck['model']); opt.load_state_dict(ck['opt']); step = ck['step']; print('استئناف من الخطوة', step, flush=True)
        if not params_finite(): print('نقطة الحفظ التالفة (NaN) لا يُستأنف منها؛ استعد نسخة سليمة من تاريخ المستودع', flush=True); sys.exit(4)
    else:
        print('نقطة الحفظ من إعداد مختلف (', {k: ck.get('cfg', {}).get(k) for k in SHAPE}, ') فيبدأ التدريب من الصفر', flush=True)
SFT_BASE = 0; START_STEP = step
if SFT and step >= CFG['steps']:   # أفق الجدول بلغته نقطة الاستئناف: بلا هذا تدور الحلقة صفر خطوات وتُعلَن «ناجحة» (٣٠ محاولة بلا أي تدريب)
    SFT_BASE = step; CFG['steps'] = step + int(os.environ.get('SFT_STEPS') or 6000); print('الضبط: أفق جديد من الخطوة', SFT_BASE, 'إلى', CFG['steps'], flush=True)
def lr_at(s):
    w = 200; s -= SFT_BASE; n = CFG['steps'] - SFT_BASE
    if s < w: return CFG['lr'] * (s + 1) / w
    p = min(1.0, (s - w) / max(1, n - w)); return CFG['lr'] * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * p)))
@torch.no_grad()
def evaluate(n=20):
    model.eval(); L = []
    for _ in range(n):
        x, y = batch_of(val, CFG['mb'], CFG['T'])
        with torch.autocast(dev, dtype=torch.float16, enabled=(dev == 'cuda')): _, l = model(x, y)
        L.append(l.item())
    model.train(); return float(np.mean(L))
def save(tag):
    if not params_finite(): print('رفض الحفظ: أوزان غير متناهية', flush=True); sys.exit(3)
    p = OUT + '/last.pt'; torch.save({'model': model.state_dict(), 'opt': opt.state_dict(), 'step': step, 'cfg': CFG}, p + '.tmp'); os.replace(p + '.tmp', p)   # ذرّي: قتل العملية أثناء الحفظ لا يترك ملفًا مبتورًا
    hf_put(p, 'last.pt'); json.dump({'step': step, 'cfg': CFG, 'params': npar, 'vocab': V}, open(OUT + '/status.json', 'w')); hf_put(OUT + '/status.json')
# ٤) حلقة التدريب بمهلة زمنية
budget = 0 if EVAL_ONLY else HOURS * 3600 - 420; model.train(); t_last = time.time(); t_ck = time.time(); tokens_seen = 0; ema = None
_INJ_AT = int(os.environ.get('NAN_INJECT_AT') or 10 ** 9); _INJ_N = int(os.environ.get('NAN_INJECT_N') or 0)   # للاختبار الآلي فقط
GD = Guard(); lr_mult = 1.0; snap = None; snap_step = step
def take_snap(): return {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
if params_finite(): snap = take_snap(); snap_step = step
while step < CFG['steps'] and (time.time() - T0) < budget:
    for g in opt.param_groups: g['lr'] = lr_at(step) * lr_mult * g.get('scale', 1.0)
    tot = 0.0
    for _ in range(CFG['acc']):
        x, y = batch_of(train, CFG['mb'], CFG['T'])
        with torch.autocast(dev, dtype=torch.float16, enabled=(dev == 'cuda')): _, loss = model(x, y)
        scaler.scale(loss / CFG['acc']).backward(); tot += loss.item() / CFG['acc']
    if _INJ_N > 0 and step >= _INJ_AT: tot = float('nan'); _INJ_N -= 1
    if not finite(tot):   # خسارة غير متناهية: لا تُطبَّق الخطوة ولا تُحدَّث الأوزان
        opt.zero_grad(set_to_none=True); act = GD.observe(False)
        print(f"خسارة غير متناهية عند الخطوة {step} (مقياس {scaler.get_scale():.0f}، lr {lr_at(step) * lr_mult:.2e}) → {act}", flush=True)
    else:
        scaler.unscale_(opt); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True); step += 1; act = GD.observe(True)
        if step % 25 == 0 and not params_finite(): act = GD.corrupted(); print(f"أوزان غير متناهية عند الخطوة {step} → {act}", flush=True)
    if act == 'abort': print(f"إيقاف: خسارة/أوزان غير متناهية بعد {GD.max_restores} استعادات؛ لا حفظ ولا رفع", flush=True); sys.exit(3)
    if act == 'restore':
        if snap is None: print('لا لقطة سليمة للاستعادة', flush=True); sys.exit(3)
        model.load_state_dict(snap); step = snap_step; lr_mult *= 0.5; scaler = torch.amp.GradScaler(enabled=(dev == 'cuda'))
        for o in getattr(opt, 'opts', [opt]): o.state.clear()
        print(f"استعادة اللقطة عند الخطوة {step}: معدل التعلّم ×{lr_mult} (استعادة {GD.restores})", flush=True); continue
    if act == 'skip': continue
    tokens_seen += CFG['mb'] * CFG['acc'] * CFG['T']; ema = ema_update(ema, tot)
    if step % 25 == 0: print(f"خطوة {step} خسارة {(ema if ema is not None else float('nan')):.3f} lr {lr_at(step) * lr_mult:.2e} رمز/ث {tokens_seen/(time.time()-t_last+1e-9):.0f}", flush=True)
    if step % 250 == 0:
        vx = evaluate(); print(f"تحقق {step}: خسارة {vx:.3f}", flush=True)
        if finite(vx) and params_finite(): snap = take_snap(); snap_step = step
    if time.time() - t_ck > SAVE_EVERY: save('mid'); t_ck = time.time()
if EVAL_ONLY:
    exec(open(os.environ['LAB'], encoding='utf8').read()); sys.exit(0)
if step == START_STEP and not os.environ.get('LAB'):   # (تشغيل المعمل/التقييم بلا تدريب مشروع فلا يُرفض) جولة تدريب بلا خطوة واحدة ليست نجاحًا: تُرفض ظاهرًا بدل أن تُحفظ وتُرفع كأنها تدريب
    print('لم تُنفَّذ أي خطوة تدريب (بدأت من الخطوة', START_STEP, 'والأفق', CFG['steps'], '): لا حفظ ولا رفع', flush=True); sys.exit(7)
vl = evaluate(50)
if not finite(vl) or not params_finite(): print('نهاية غير سليمة: خسارة التحقق', vl, '— لا حفظ ولا تصدير ولا رفع', flush=True); sys.exit(3)
print(f"نهاية التشغيل: خطوة {step} خسارة تحقق {vl:.3f} حيرة {math.exp(vl):.1f}", flush=True)
save('end')
# ٥) تصدير الأوزان بصيغة npz (fp32) لتحميلها بمحركنا المستقل لاحقًا + عيّنات توليد
np.savez(OUT + '/nawa_lm.npz', **{k: v.float().cpu().numpy() for k, v in model.state_dict().items()}); json.dump(dict(CFG, vocab=V, params=npar, step=step, val_loss=vl), open(OUT + '/nawa_lm.json', 'w'))
hf_put(OUT + '/nawa_lm.npz'); hf_put(OUT + '/nawa_lm.json'); UP.finish()
@torch.no_grad()
def gen(prompt, n=60, k=20):
    ids = torch.tensor([tok.encode(prompt).ids], device=dev); model.eval()
    for _ in range(n):
        lg, _ = model(ids[:, -CFG['T']:]); p = F.softmax(lg[0, -1].float(), -1); v, ix = p.topk(k); ids = torch.cat([ids, ix[torch.multinomial(v, 1)].view(1, 1)], 1)
    return tok.decode(ids[0].tolist())
for pr in ['بسم الله الرحمن الرحيم', 'قال رسول الله صلى الله عليه وسلم', 'الحمد لله رب العالمين', 'باب في أحكام الصلاة', 'اختلف الفقهاء في']:
    try: print('>>', gen(pr).replace('\n', ' '), flush=True)
    except Exception as e: print('تعذّر التوليد التجريبي (لا يؤثر في الأوزان المرفوعة):', repr(e)[:160], flush=True); break

if os.environ.get('LAB'): exec(open(os.environ['LAB'], encoding='utf8').read())
