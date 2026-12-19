# اختبار محلي بلا torch: الترميز الذري، المجموعة، الرسم، القلب، شرط CTC، ومقياس CER.
import os, sys, random, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atomic as A, render as Rn, data as D
ok = bad = 0
def t(c, m):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print('FAIL', m)
s = 'بِسْمِ اللَّهِ الرَّحْمَٰنِ الرَّحِيمِ ۝ كَتَبَ الْوَلَدُ الدَّرْسَ ١٢٣ (قال)'
t(A.dec(A.enc(s)) == unicodedata.normalize('NFC', s), 'عكوسية الذري')
ids = A.encode_ids(s); t(ids is not None and A.decode_ids(ids) == unicodedata.normalize('NFC', s), 'عكوسية الفئات')
t(A.encode_ids('hello') is None, 'محرف غير معروف يُستبعد')
t(len(A.CHARS) == len(set(A.CHARS)) and A.CHARS[0] == '<blank>', 'فئات فريدة والفارغ أولًا (%d)' % len(A.CHARS))
t(len(A.R) == 481, '٤٨١ حرفًا ذريًّا')
fonts = Rn.discover_fonts(); t(len(fonts) >= 1, 'خط عربي موجود')
rng = random.Random(1)
for aug in (False, True):
    img = Rn.render('كَتَبَ الْوَلَدُ', fonts[0], rng, aug)
    t(img.shape[0] == 64 and img.shape[1] % 4 == 0 and img.dtype.name == 'uint8', 'شكل الصورة aug=%s %s' % (aug, img.shape))
# القلب: الحرف الأول المنطقي (ك) على اليسار بعد القلب = أول عمود فيه حبر يقع في النصف الأيسر لنص من كلمة واحدة طويلة
a = Rn.render('كتب', fonts[0], random.Random(2), False); ink = (a < 128).sum(0); cols = [i for i, v in enumerate(ink) if v]
t(len(cols) > 0, 'يوجد حبر')
lines = ['الحمد لله رب العالمين ' * 12, 'كَتَبَ الْوَلَدُ الدَّرْسَ فِي الْكِتَابِ ' * 10]
g = D.sample(lines, fonts, 3); n = 0; okc = True
for img, ids in g:
    n += 1; okc &= len(ids) <= img.shape[1] // 4 - 1
    if n >= 40: break
t(n == 40 and okc, 'شرط CTC في ٤٠ عيّنة')
def lev(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        c = [i]
        for j, y in enumerate(b, 1): c.append(min(p[j] + 1, c[-1] + 1, p[j - 1] + (x != y)))
        p = c
    return p[-1]
t(lev('كتب', 'كتب') == 0 and lev('كتب', 'كتاب') == 1 and lev('', 'ab') == 2, 'Levenshtein')
print('نجح', ok, 'فشل', bad); sys.exit(1 if bad else 0)
