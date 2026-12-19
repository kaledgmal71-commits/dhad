# قارئ أسطر OCR من الصفر: CNN غير متماثل (تصغير رأسي ×٨ وأفقي ×٤) ← ترميز موضعي Conv1d ← Transformer pre-LN ← CTC على فئات الترميز الذري.
# المنهج منشور (Apache-2.0 لـ Waraqa وهو مرجع المقارنة)؛ الشيفرة والأوزان والبيانات هنا خاصة بنا.
import math, torch, torch.nn as nn, torch.nn.functional as F
def block(i, o, pool): return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.GELU(), nn.MaxPool2d(pool))
class LineReader(nn.Module):
    def __init__(s, ncls, d=384, L=6, H=6, ff=1536, drop=0.1):
        super().__init__()
        s.cnn = nn.Sequential(block(1, 32, (2, 2)), block(32, 64, (2, 2)), block(64, 128, (2, 1)), block(128, 192, (1, 1)))   # ٦٤×W ← ٨×W/٤
        s.proj = nn.Linear(192 * 8, d); s.pos = nn.Conv1d(d, d, 7, padding=3, groups=d)
        layer = nn.TransformerEncoderLayer(d, H, ff, drop, activation='gelu', batch_first=True, norm_first=True)
        s.enc = nn.TransformerEncoder(layer, L, enable_nested_tensor=False); s.ln = nn.LayerNorm(d); s.head = nn.Linear(d, ncls)
    def forward(s, x, lens=None):   # x: (B,1,64,W) في [0,1] — lens: الإطارات الصالحة لكل عيّنة
        h = s.cnn(x); B, C, Hh, T = h.shape
        h = h.permute(0, 3, 1, 2).reshape(B, T, C * Hh); h = s.proj(h); h = h + s.pos(h.transpose(1, 2)).transpose(1, 2)
        mask = None if lens is None else (torch.arange(T, device=h.device)[None, :] >= lens[:, None])
        h = s.enc(h, src_key_padding_mask=mask); return s.head(s.ln(h))   # (B,T,ncls)
def nparams(m): return sum(p.numel() for p in m.parameters())
def ctc_loss(logits, lens, targets, tlens):
    lp = F.log_softmax(logits.float(), -1).transpose(0, 1)   # (T,B,C)
    return F.ctc_loss(lp, targets, lens, tlens, blank=0, zero_infinity=True)
def greedy(logits, lens):
    ids = logits.argmax(-1).cpu().tolist(); out = []
    for b, row in enumerate(ids):
        prev = -1; seq = []
        for t in row[:int(lens[b])]:
            if t != prev and t != 0: seq.append(t)
            prev = t
        out.append(seq)
    return out
