# يختبر محسّن Muon + AdamW بالمغلّف نفسه في train.py: الخسارة تنزل، ونقطة الحفظ تُستعاد.
import sys, torch; sys.path.insert(0, 'tools/lm')
from arch_v2 import Muon
m = torch.nn.Sequential(torch.nn.Linear(16, 32, bias=False), torch.nn.ReLU(), torch.nn.Linear(32, 4, bias=True))
mats = [p for p in m.parameters() if p.dim() == 2]; rest = [p for p in m.parameters() if p.dim() < 2]
class Multi:
    def __init__(s, opts): s.opts = opts; s.param_groups = [g for o in opts for g in o.param_groups]
    def step(s):
        for o in s.opts: o.step()
    def zero_grad(s, set_to_none=True):
        for o in s.opts: o.zero_grad(set_to_none=set_to_none)
    def state_dict(s): return {'multi': [o.state_dict() for o in s.opts]}
    def load_state_dict(s, d):
        for o, sd in zip(s.opts, d['multi']): o.load_state_dict(sd)
om = Muon(mats, lr=0.02); oa = torch.optim.AdamW(rest, lr=1e-3); opt = Multi([om, oa])
for g in om.param_groups: g['scale'] = 0.02 / 1e-3
x = torch.randn(256, 16); y = (x[:, 0] > 0).long() + 2 * (x[:, 1] > 0).long(); l0 = None
scaler = torch.amp.GradScaler(enabled=False)
for i in range(120):
    for g in opt.param_groups: g['lr'] = 1e-3 * g.get('scale', 1.0)
    loss = torch.nn.functional.cross_entropy(m(x), y); scaler.scale(loss).backward(); scaler.unscale_(opt); torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0); scaler.step(opt); scaler.update(); opt.zero_grad(set_to_none=True)
    l0 = l0 or loss.item()
sd = opt.state_dict(); opt.load_state_dict(sd)
print('loss', round(l0, 3), '->', round(loss.item(), 3)); assert loss.item() < l0 * 0.5, 'لم تنزل الخسارة'; print('OK')
