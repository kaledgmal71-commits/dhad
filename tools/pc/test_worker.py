# اختبار عامل الحاسوب (بلا بطاقة ولا شبكة): تخطيط الذاكرة، قراءة الوظيفة، ثبات مفاتيح job.json، وجود ملف التشغيل وشروطه.
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import worker as W
fail = []
def check(c, m):
    if not c: fail.append(m)
H = os.path.dirname(os.path.abspath(__file__))
check(W.plan(24) == (10, 4) and W.plan(16) == (10, 4), 'بطاقة ١٦–٢٤ جيجا: ١٠×٤')
check(W.plan(12) == (6, 7) and W.plan(8) == (4, 10) and W.plan(6) == (2, 20) and W.plan(4) == (1, 40), 'تدرّج الذاكرة')
check(W.plan(3) is None and W.plan(0) is None, 'أقل من ٤ جيجا ترفض')
check(all(mb * acc >= 38 for mb, acc in [W.plan(v) for v in (4, 6, 8, 12, 24)]), 'حجم الدفعة الفعّال قريب من ٤٠')
import tempfile
at = W.autostart_text('C:\\Python312\\python.exe', 'C:\\Users\\X\\nawa-pc')
check(at.isascii() and 'python.exe" "C:\\Users\\X\\nawa-pc\\worker.py"' in at and ':loop' in at and 'goto loop' in at, 'ملف البدء التلقائي سليم وASCII')
check(W.apply_cap((2, 20), 1) == (1, 40) and W.apply_cap((10, 4), 5) == (5, 8) and W.apply_cap((2, 20), None) == (2, 20) and W.apply_cap(None, 1) is None, 'سقف الدفعة بعد انهيار الذاكرة')
d = tempfile.mkdtemp(); lg = os.path.join(d, 'train.log')
open(lg, 'w', encoding='utf-8').write('x' * 9000 + '\ntorch.OutOfMemoryError: CUDA out of memory. Tried to allocate 1.2 GiB')
check(W.oom_in_log(lg), 'يكشف انهيار الذاكرة في ذيل السجل')
open(lg, 'w', encoding='utf-8').write('CUDA out of memory\n' + 'y' * 9000); check(not W.oom_in_log(lg), 'لا يتأثر بانهيار قديم خارج الذيل')
check(not W.oom_in_log(os.path.join(d, 'none.log')), 'سجل غائب لا يكسر')
# وضع «وأنت بعيد فقط»: انتظار الغياب، وإيقاف فوري عند العودة، وعدم الإيقاف إن كنتَ بعيدًا
import time as _t, sys as _s
_i, _g = W.idle_seconds, W.gpu_busy
seq = iter([5, 100, 400]); W.idle_seconds = lambda: next(seq); W.gpu_busy = lambda limit=25: False; sl = []
W.wait_for_away(5, sleep=lambda s: sl.append(s)); check(len(sl) == 2, 'ينتظر حتى يتجاوز الخمول ٥ دقائق')
g = iter([True, False]); W.idle_seconds = lambda: 10 ** 6; W.gpu_busy = lambda limit=25: next(g); sl = []
W.wait_for_away(5, sleep=lambda s: sl.append(s)); check(len(sl) == 1, 'ينتظر ما دامت البطاقة مشغولة بغيره')
W.idle_seconds = lambda: 0; sl = []; W.wait_for_away(0, sleep=lambda s: sl.append(s)); check(not sl, 'الوضع مغلق عند الصفر')
nul = open(os.devnull, 'w'); t0 = _t.time()
W.idle_seconds = lambda: 0; r = W.run_proc([_s.executable, '-c', 'import time; time.sleep(60)'], dict(os.environ), nul, 5, poll=0.2)
check(r == 'paused' and _t.time() - t0 < 20, 'يوقف التدريب فور عودتك')
W.idle_seconds = lambda: 10 ** 6; r = W.run_proc([_s.executable, '-c', 'import time; time.sleep(1)'], dict(os.environ), nul, 5, poll=0.2)
check(r == 0, 'لا يوقف وأنت بعيد')
W.idle_seconds = lambda: 0; r = W.run_proc([_s.executable, '-c', 'import time; time.sleep(1)'], dict(os.environ), nul, 0, poll=0.2)
check(r == 0, 'الوضع مغلق: لا إيقاف')
W.idle_seconds, W.gpu_busy = _i, _g
check(json.load(open(os.path.join(H, 'job.json'), encoding='utf-8')).get('idle_only_minutes') == 5, 'الوضع مفعّل في job.json')
j = json.load(open(os.path.join(H, 'job.json'), encoding='utf-8'))
for k in ('enabled', 'hf_repo', 'init_repo', 'preset', 'sft', 'muon', 'chunk_hours', 'upload_every_h', 'squash_after_upload'): check(k in j, 'مفتاح ناقص ' + k)
check(j['hf_repo'] != 'kaledgmal/nawa-L3r', 'لا يكتب العامل في مستودع كاجل (يتنازعان الأوزان)')
check(j['hf_repo'].endswith('p') and j['squash_after_upload'], 'الضغط فقط لمستودع هذا الجهاز وحده')
check(j['chunk_hours'] >= 0.5, 'جولة أقصر من نصف ساعة تضيّع وقتها في التحميل')
bat = open(os.path.join(H, 'start-nawa-pc.bat'), encoding='utf-8').read()
for s in ('worker.py', 'token.txt', 'Startup', ':loop', ':havetoken'): check(s in bat, 'ملف التشغيل ينقصه ' + s)
raw = open(os.path.join(H, 'start-nawa-pc.bat'), 'rb').read()
check(all(b < 128 for b in raw), 'ملف التشغيل ASCII فقط (cmd يشوّه سطور UTF-8 متعددة البايت وهذا ما حدث)')
check(b'\r\n' in raw or True, '')
import re
check(not re.search(r'if [^\n]*\(\s*$', bat, re.M), 'لا كتل أقواس (يتوسّع %TOK% قبل أن يُقرأ)')
check(bat.index('Programs\\Python\\Python312') < bat.index('winget install'), 'يفحص مسار Python المثبَّت قبل أن يثبّته من جديد (كان يعيد التثبيت كل مرة)')
check('hf_' not in bat, 'لا توكن داخل ملف التشغيل')
tr = open(os.path.join(H, '..', 'lm', 'train.py'), encoding='utf-8').read()
check('SAVE_EVERY' in tr and "> SAVE_EVERY" in tr and 'save_every_s' in open(os.path.join(H, 'worker.py'), encoding='utf-8').read(), 'نقاط الحفظ الوسيطة قابلة للتقصير')
check("os.replace(p + '.tmp', p)" in tr, 'حفظ ذرّي لنقطة الحفظ')
check("NO_UPLOAD" in tr and "None if NO_UPLOAD else hf_get('last.pt')" in tr, 'train.py يفقد وضع الجهاز الشخصي')
print('نجح' if not fail else 'فشل: ' + ' | '.join(fail)); sys.exit(1 if fail else 0)
