# اختبار حارس NaN في train.py على معالج بتدريب مصغّر حقيقي (PRESET=smoke) مع حقن NaN متعمَّد. يحتاج torch وtokenizers.
import shutil, os, sys, subprocess, tempfile, json, random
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
# مسار الضبط (SFT) مع الأمثلة الإضافية، بلا شبكة: لم يكن للحارس اختبار لهذا المسار (HUB_LOCAL يقرأ الملفات من مجلد محلي)
from sft_data import render, QTAG, ATAG
rc0, o0, out_s = run(10 ** 9, 0)
hub = tempfile.mkdtemp()
if rc0 == 0:
    for f in ('tokenizer.json', 'last.pt'): shutil.copy(out_s + '/' + f, hub + '/' + f)
    g = [dict(task='locate', shard='x', text=render([('كتاب', 'قال النبي صلى الله عليه وسلم إنما الأعمال بالنيات وإنما لكل امرئ ما نوى')], 'أين ورد قولهم: «إنما الأعمال بالنيات»؟') + '«إنما الأعمال بالنيات» — [1]') for _ in range(60)]
    open(hub + '/sft.jsonl', 'w', encoding='utf8').write('\n'.join(json.dumps(r, ensure_ascii=False) for r in g) + '\n')
    ex = [dict(task='takhrij', shard='takhrij', text=QTAG + '\nخرّج الحديث: عن عمر قال: «إنما الأعمال بالنيات»%d\n' % i + ATAG + '\nأخرجه البخاري (١) ومسلم (١٩٠٧)') for i in range(40)]
    open(hub + '/extra.jsonl', 'w', encoding='utf8').write('\n'.join(json.dumps(r, ensure_ascii=False) for r in ex) + '\n')
    rc, o, _ = run(10 ** 9, 0, {'SFT': '1', 'HUB_LOCAL': hub, 'INIT_REPO': 'u/init', 'SFT_REPO': 'u/sft', 'SFT_EXTRA': 'u/books:extra.jsonl'})
    t(rc == 0 and 'أمثلة الضبط' in o and 'أمثلة إضافية دخلت التدريب 40' in o and 'نهاية التشغيل' in o, 'الضبط مع الأمثلة الإضافية يكتمل ويدخلها (rc=%s)\n%s' % (rc, o[-700:]))
    rc, o, _ = run(10 ** 9, 0, {'SFT': '1', 'HUB_LOCAL': hub, 'INIT_REPO': 'u/init', 'SFT_REPO': 'u/sft', 'SFT_EXTRA': 'u/books:غائب.jsonl'})
    t(rc == 0 and 'تعذّر تحميل الأمثلة الإضافية' in o and 'أمثلة إضافية دخلت التدريب 0' in o, 'غياب الأمثلة الإضافية يُبلَّغ عنه ولا يوقف الضبط (rc=%s)\n%s' % (rc, o[-500:]))
# أفق الضبط عند الاستئناف: نقطة حفظ بلغت أفق الجدول (٢٤) كانت تعطي صفر خطوات «ناجحة»؛ الآن يمتد الأفق من نقطة الاستئناف، والجولة التي لا تنفّذ خطوة تُرفض برمز ٧
if rc0 == 0:
    base = dict(os.environ, DATA=d, OUT=out_s, PRESET='smoke', HOURS='0.5', MAX_STEPS='24', HF_TOKEN='', PYTHONIOENCODING='utf-8', SFT='1', HUB_LOCAL=hub, INIT_REPO='u/init', SFT_REPO='u/sft', SFT_EXTRA='u/books:extra.jsonl')
    import shutil as _sh; keep = tempfile.mkdtemp(); _sh.copytree(out_s, keep + '/o')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'train.py')], env=dict(base, SFT_STEPS='10'), capture_output=True, text=True, timeout=1500); o = r.stdout + r.stderr
    t(r.returncode == 0 and 'استئناف من الخطوة 24' in o and 'الضبط: أفق جديد' in o and 'نهاية التشغيل: خطوة 34' in o, 'الضبط المستأنف عند الأفق ينفّذ خطوات جديدة (rc=%s)\n%s' % (r.returncode, o[-700:]))
    _sh.rmtree(out_s); _sh.copytree(keep + '/o', out_s)
    r = subprocess.run([sys.executable, os.path.join(HERE, 'train.py')], env=dict(base, SFT_STEPS='0'), capture_output=True, text=True, timeout=1500); o = r.stdout + r.stderr
    t(r.returncode == 7 and 'لم تُنفَّذ أي خطوة تدريب' in o, 'جولة بلا خطوة تُرفض برمز ٧ (rc=%s)\n%s' % (r.returncode, o[-500:]))
# تشغيل معمل/تقييم (LAB) بميزانية صفر لا يُرفض برمز ٧: يمرّ إلى سكربت المعمل (كسر الحارس تقييم م٩ ثلاث مرات على كاجل)
lab = tempfile.mkdtemp() + '/lab_probe.py'; open(lab, 'w', encoding='utf8').write("print('LAB-RAN', flush=True)\n")
out_l = tempfile.mkdtemp()
r = subprocess.run([sys.executable, os.path.join(HERE, 'train.py')], env=dict(os.environ, DATA=d, OUT=out_l, PRESET='smoke', HOURS='0.05', MAX_STEPS='24', HF_TOKEN='', PYTHONIOENCODING='utf-8', LAB=lab), capture_output=True, text=True, timeout=1500); o = r.stdout + r.stderr
t(r.returncode != 7 and 'LAB-RAN' in o, 'تشغيل المعمل بلا خطوات لا يُرفض برمز ٧ ويبلغ سكربت المعمل (rc=%s)\n%s' % (r.returncode, o[-500:]))
print('نجح', ok, 'فشل', bad); sys.exit(1 if bad else 0)
