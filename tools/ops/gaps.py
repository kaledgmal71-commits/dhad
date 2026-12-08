# طابور فجوات نواة: يعيد توليد gaps.json من الجرد (المرجع الوحيد) دون فقد حالة العمل، ويختار التالي لكل مسار.
import json, re, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); INV = os.path.join(HERE, '..', '..', 'docs', 'جرد-النواقص-الكامل.md'); OUT = os.path.join(HERE, 'gaps.json')
GPU = re.compile('تدريب|SFT|وزن|تضمين|نموذج|مجزّئ|مجزئ|تقييم|ضبط|تقطير|تكميم|LoRA|تعلّم|ت٢|ش١٢|ش١١'); UI = re.compile('واجهة|لوحة|صفحة|محرر|الموقع|تثبيت|خط يرسم'); DEC = re.compile('ينتظر|قرارك|موافقة|ترخيص')
RUN = {'gpu': 'train-eval-promote', 'engine': 'engine-module', 'ui': 'ui-change', 'claude': 'decision'}
def lane(t): return 'claude' if DEC.search(t) else 'gpu' if GPU.search(t) else 'ui' if UI.search(t) else 'engine'
def parse(text):
    sec = ''; items = []
    for ln in text.split('\n'):
        if ln.startswith('#'): sec = ln.lstrip('# ').strip(); continue
        if not ln.startswith('|') or set(ln.replace('|', '').strip()) <= set('-: '): continue
        c = [x.strip() for x in ln.strip('|').split('|')]
        if len(c) < 2 or c[0] in ('البند', '#') or not re.search('[⬜◐🟡⚠]', c[1]): continue
        l = lane(c[0] + ' ' + c[1]); items.append({'section': sec, 'title': c[0][:140], 'status': c[1][:60], 'lane': l, 'runbook': RUN[l]})
    return items
def refresh(prev=None):
    old = {i['title']: i for i in (prev or [])}; items = parse(open(INV, encoding='utf8').read()); n = 0
    for i in items:
        o = old.get(i['title'])
        i['id'] = o['id'] if o else None; i['done'] = bool(o and o.get('done')); i['note'] = (o or {}).get('note', '')
    mx = max([int(i['id'][1:]) for i in items if i['id']] + [0])
    for i in items:
        if not i['id']: mx += 1; i['id'] = 'G%03d' % mx
    return items
def next_per_lane(items):
    out = {}
    for i in items:
        if not i['done'] and i['lane'] not in out: out[i['lane']] = i
    return out
if __name__ == '__main__':
    prev = json.load(open(OUT, encoding='utf8'))['items'] if os.path.exists(OUT) else []
    items = refresh(prev); d = {'ملاحظة': 'طابور فجوات نواة الآلي، مولَّد من docs/جرد-النواقص-الكامل.md (المرجع الوحيد). lane: engine=وحدة ضاد تُبنى وتُختبر؛ gpu=سلم الترقي؛ ui=واجهة بمعاينة؛ claude=ما لا تستطيعه نواة بعد (يُسجَّل وتُعلَّم بناءه). الكتيّبات في runbooks/.', 'items': items}
    json.dump(d, open(OUT, 'w', encoding='utf8'), ensure_ascii=False, indent=1); print(len(items), {k: v['id'] for k, v in next_per_lane(items).items()})
