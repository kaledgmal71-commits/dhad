# مصدر الأسطر: يقصّ النص إلى مقاطع بطول سطر كتاب (٢٠–٧٠ حرفًا) عند حدود الكلمات، ويُنتج (صورة، فئات).
import random, re, numpy as np
import atomic as A, render as Rn
def segments(lines, rng, lo=20, hi=70):
    for ln in lines:
        ws = ln.split(); i = 0
        while i < len(ws):
            n = rng.randint(lo, hi); seg = []; c = 0
            while i < len(ws) and c + len(ws[i]) + 1 <= n: seg.append(ws[i]); c += len(ws[i]) + 1; i += 1
            if not seg and i < len(ws): seg = [ws[i][:hi]]; i += 1
            if seg: yield ' '.join(seg)
STRIP = re.compile('[\u064b-\u0652\u0670]')
def sample(lines, fonts, seed, aug=True, strip_p=0.5):
    rng = random.Random(seed)
    while True:
        for seg in segments(rng.sample(lines, min(len(lines), 64)), rng):
            if rng.random() < strip_p: seg = STRIP.sub('', seg)   # كتب كثيرة بلا تشكيل
            ids = A.encode_ids(seg)
            if not ids: continue
            img = Rn.render(seg, rng.choice(fonts), rng, aug)
            if len(ids) > img.shape[1] // 4 - 1: continue   # شرط CTC: الإطارات ≥ الفئات
            yield img, ids
def builtin_lines(n=400, seed=0):
    """نص تجريبي صغير للاختبار السريع فقط (التدريب الحقيقي من TEXT)."""
    rng = random.Random(seed)
    ws = 'الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ الرَّحْمَٰنِ الرَّحِيمِ مَالِكِ يَوْمِ الدِّينِ إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ اهْدِنَا الصِّرَاطَ الْمُسْتَقِيمَ قال رسول الله صلى الله عليه وسلم إنما الأعمال بالنيات وإنما لكل امرئ ما نوى كتب الولد الدرس في الكتاب'.split()
    return [' '.join(rng.choice(ws) for _ in range(rng.randint(8, 30))) for _ in range(n)]
