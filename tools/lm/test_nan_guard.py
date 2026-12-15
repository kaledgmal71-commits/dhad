import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nan_guard import Guard, ema_update, finite
ok = bad = 0
def t(c, m):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print('FAIL', m)
t(finite(1.5) and not finite(float('nan')) and not finite(float('inf')) and not finite(None), 'finite')
g = Guard(max_bad=3, max_restores=2)
t([g.observe(True), g.observe(False), g.observe(False)] == ['ok', 'skip', 'skip'], 'تخطٍّ أول خطوتين سيئتين')
t(g.observe(False) == 'restore', 'الثالثة المتتالية تستعيد')
t(g.observe(False) == 'skip' and g.observe(True) == 'ok' and g.bad == 0, 'خطوة سليمة تصفّر العدّاد')
seq = [g.observe(False) for _ in range(3)]; t(seq == ['skip', 'skip', 'restore'], 'الاستعادة الثانية')
seq = [g.observe(False) for _ in range(3)]; t(seq == ['skip', 'skip', 'abort'], 'بعد الحدّ يوقف: %s' % seq)
g2 = Guard(max_restores=1); t([g2.corrupted(), g2.corrupted()] == ['restore', 'abort'], 'أوزان تالفة: استعادة ثم إيقاف')
e = ema_update(None, 2.0); e = ema_update(e, float('nan')); t(e == 2.0, 'NaN لا يسمّم المتوسط')
e = ema_update(e, 3.0); t(abs(e - (0.98 * 2.0 + 0.02 * 3.0)) < 1e-9, 'المتوسط يستأنف بعد NaN')
t(ema_update(None, float('inf')) is None, 'inf أول مرة لا يبدأ المتوسط')
print('نجح', ok, 'فشل', bad); sys.exit(1 if bad else 0)
