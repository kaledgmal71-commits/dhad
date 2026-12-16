# يقيس خسارة أوزان L2 وL1 وmuon بكل من المجزّئين (lm-base وL1) على نص عربي: المجزّئ الصحيح يعطي خسارة أقل بفارق كبير.
import os, sys, glob, json, math, subprocess
subprocess.run([sys.executable, '-m', 'pip', '-q', 'install', 'torch', '--index-url', 'https://download.pytorch.org/whl/cpu'], check=True)
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from huggingface_hub import hf_hub_download as H
from tokenizers import Tokenizer
T = os.environ.get('HF_TOKEN'); torch.set_num_threads(os.cpu_count() or 2)
class RMS(nn.Module):
    def __init__(s, d): super().__init__(); s.w = nn.Parameter(torch.ones(d))
    def forward(s, x): return x * torch.rsqrt(x.float().pow(2).mean(-1, keepdim=True) + 1e-6).to(x.dtype) * s.w
def rope(x, cos, sin):
    x1, x2 = x[..., ::2], x[..., 1::2]; return torch.stack((x1 * cos - x2 * sin, x1 * sin + x2 * cos), -1).flatten(-2).to(x.dtype)
class Block(nn.Module):
    def __init__(s, d, H):
        super().__init__(); s.H = H; s.n1 = RMS(d); s.n2 = RMS(d); s.qkv = nn.Linear(d, 3 * d, bias=False); s.o = nn.Linear(d, d, bias=False)
        h = int(8 * d / 3 / 64) * 64; s.g = nn.Linear(d, h, bias=False); s.u = nn.Linear(d, h, bias=False); s.dn = nn.Linear(h, d, bias=False)
    def forward(s, x, cos, sin):
        B, T_, D = x.shape; q, k, v = s.qkv(s.n1(x)).view(B, T_, 3, s.H, D // s.H).permute(2, 0, 3, 1, 4)
        q, k = rope(q, cos[:T_], sin[:T_]), rope(k, cos[:T_], sin[:T_])
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True).transpose(1, 2).reshape(B, T_, D)
        x = x + s.o(a); h = s.n2(x); return x + s.dn(F.silu(s.g(h)) * s.u(h))
class GPT(nn.Module):
    def __init__(s, V, d, L, H, Tm):
        super().__init__(); s.emb = nn.Embedding(V, d); s.blocks = nn.ModuleList(Block(d, H) for _ in range(L)); s.nf = RMS(d)
        inv = 1.0 / (10000 ** (torch.arange(0, d // H, 2).float() / (d // H))); f = torch.outer(torch.arange(Tm).float(), inv)
        s.register_buffer('cos', f.cos(), persistent=False); s.register_buffer('sin', f.sin(), persistent=False)
    def forward(s, x):
        h = s.emb(x)
        for b in s.blocks: h = b(h, s.cos, s.sin)
        return F.linear(s.nf(h), s.emb.weight)
# نص التقييم: وثائق عربية من المستودع نفسه (متنوعة المفردات)
txt = ''
for p in sorted(glob.glob('docs/*.md'))[:12] + sorted(glob.glob('tools/ops/runbooks/*.md')): txt += open(p, encoding='utf8').read() + '\n'
txt = ''.join(c for c in txt if c == '\n' or '؀' <= c <= 'ۿ' or c == ' ')[:90000]
print('أحرف التقييم', len(txt), flush=True)
toks = {'lm-base': Tokenizer.from_file(H('kaledgmal/nawa-lm-base', 'tokenizer.json', token=T)), 'L1': Tokenizer.from_file(H('kaledgmal/nawa-L1', 'tokenizer.json', token=T))}
def loss(repo, tk):
    cfg = json.load(open(H(repo, 'nawa_lm.json', token=T))); z = np.load(H(repo, 'nawa_lm.npz', token=T))
    m = GPT(cfg['vocab'], cfg['d'], cfg['L'], cfg['H'], cfg['T']); m.load_state_dict({k: torch.from_numpy(z[k]) for k in z.files}, strict=False); m.eval()
    ids = tk.encode_batch([txt])[0].ids; W = 256; tot = n = 0
    with torch.no_grad():
        for i in range(0, min(len(ids) - W - 1, W * 24), W):
            x = torch.tensor([ids[i:i + W]]); y = torch.tensor([ids[i + 1:i + W + 1]])
            tot += F.cross_entropy(m(x).float().view(-1, cfg['vocab']), y.view(-1), reduction='sum').item(); n += W
    return tot / n, len(ids), len(txt) / max(len(ids), 1)
for repo in ['kaledgmal/nawa-lm-base-muon', 'kaledgmal/nawa-L1', 'kaledgmal/nawa-L2']:
    for name, tk in toks.items():
        l, nt, cpt = loss(repo, tk); print('%-28s مجزّئ %-8s خسارة %.3f | رموز %d | أحرف/رمز %.2f' % (repo.split('/')[1], name, l, nt, cpt), flush=True)
