# اختبار حارس NaN في train.py على معالج بتدريب مصغّر حقيقي (PRESET=smoke) مع حقن NaN متعمَّد. يحتاج torch وtokenizers.
import os, sys, subprocess, tempfile, json, random
HERE = os.path.dirname(os.path.abspath(__file__)); ok = bad = 0
def t(c, m):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print('FAIL', m)
d = tempfile.mkdtemp(); rnd = random.Random(0)
words = 'الحمد لله رب العالمين الرحمن الرحيم مالك يوم الدين إياك نعبد وإياك نستعين اهدنا الصراط المستقيم قال رسول الله صلى الله عليه وسلم'.split()
open(d + '/corp.txt', 'w', encoding='utf8').write('\n\n'.join(' '.join(rnd.choice(words) for _ in range(220)) for _ in range(1600)))
json.dump({'corp': {'rep': 1}}, open(d + '/manifest.json', 'w'))
def run(inj_at, inj_n, extra=None, data=None):
    out = tempfile.mkdtemp(); env = dict(os.environ, **(extra or {}), DATA=(data or d), OUT=out, PRESET='smoke', HOURS='0.5', MAX_STEPS='24', NAN_INJECT_AT=str(inj_at), NAN_INJECT_N=str(inj_n), HF_TOKEN='', PYTHONIOENCODING='utf-8')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'train.py')], env=env, capture_output=True, text=True, timeout=1500)
    return r.returncode, r.stdout + r.stderr, out
rc, o, out = run(10 ** 9, 0)
t(rc == 0 and 'نهاية التشغيل' in o and os.path.exists(out + '/nawa_lm.npz'), 'تشغيل سليم يكتمل ويصدّر الأوزان (rc=%s)\n%s' % (rc, o[-600:]))
rc, o, out = run(3, 4)
t(rc == 0 and 'استعادة اللقطة' in o and 'نهاية التشغيل' in o and 'nan' not in o.split('نهاية التشغيل')[-1][:40].lower(), 'NaN عابر: تخطٍّ ثم استعادة ثم إكمال سليم (rc=%s)\n%s' % (rc, o[-700:]))
rc, o, out = run(3, 100000)
t(rc == 3 and 'إيقاف' in o and not os.path.exists(out + '/nawa_lm.npz') and not os.path.exists(out + '/last.pt'), 'NaN دائم: إيقاف برمز ٣ بلا حفظ ولا تصدير (rc=%s)\n%s' % (rc, o[-700:]))
# التجزئة بالكلمة للنص المشكول (TOK_WORDSPLIT=1): يكتمل التدريب، والمجزّئ يحفظ الكلمة المشكولة في رموز أقل من التجزئة الافتراضية، والفك عكوس
dw = tempfile.mkdtemp(); dws = 'الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ الرَّحْمَٰنِ الرَّحِيمِ مَالِكِ يَوْمِ الدِّينِ إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ اهْدِنَا الصِّرَاطَ الْمُسْتَقِيمَ'.split()
open(dw + '/corp.txt', 'w', encoding='utf8').write('\n\n'.join(' '.join(rnd.choice(dws) for _ in range(220)) for _ in range(1600)))
json.dump({'corp': {'rep': 1}}, open(dw + '/manifest.json', 'w'))
from tokenizers import Tokenizer
sample = 'الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ الرَّحْمَٰنِ الرَّحِيمِ'
def toks(out): return Tokenizer.from_file(out + '/tokenizer.json')
rc, o, out0 = run(10 ** 9, 0, {}, dw); rc2, o2, out1 = run(10 ** 9, 0, {'TOK_WORDSPLIT': '1'}, dw)
t(rc == 0 and rc2 == 0, 'التدريب يكتمل بالتجزئة الافتراضية وبالتجزئة بالكلمة (rc=%s,%s)\n%s' % (rc, rc2, (o + o2)[-500:]))
if rc == 0 and rc2 == 0:
    a, b = toks(out0), toks(out1); ea, eb = a.encode(sample), b.encode(sample)
    t(len(eb.ids) * 2 < len(ea.ids), 'التجزئة بالكلمة تقلّل رموز الكلمة المشكولة إلى النصف فأقل (%d مقابل %d)' % (len(eb.ids), len(ea.ids)))
    t(b.decode(eb.ids) == sample, 'فكّ التجزئة بالكلمة عكوس على المشكول')
print('نجح', ok, 'فشل', bad); sys.exit(1 if bad else 0)
