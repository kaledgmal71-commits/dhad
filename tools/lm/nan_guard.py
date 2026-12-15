# حارس الخسارة غير المتناهية (NaN/inf) أثناء التدريب: منطق صرف بلا torch ليُختبر محليًّا.
# السياسة: خطوة سيئة → تُتخطّى؛ بعد max_bad خطوات متتالية → استعادة آخر لقطة سليمة بنصف معدل التعلّم؛ بعد max_restores استعادات → إيقاف (لا حفظ ولا رفع).
import math

def finite(x):
    try: return math.isfinite(float(x))
    except Exception: return False

class Guard:
    def __init__(s, max_bad=3, max_restores=3): s.max_bad, s.max_restores, s.bad, s.restores = max_bad, max_restores, 0, 0
    def observe(s, ok):
        """يعيد 'ok' أو 'skip' (تخطَّ الخطوة) أو 'restore' (استعد اللقطة) أو 'abort' (أوقف التشغيل بلا حفظ)."""
        if ok: s.bad = 0; return 'ok'
        s.bad += 1
        if s.bad < s.max_bad: return 'skip'
        s.bad = 0; s.restores += 1
        return 'restore' if s.restores <= s.max_restores else 'abort'

    def corrupted(s):
        """أوزان غير متناهية اكتُشفت: استعادة فورية (تُحسب استعادة)، أو إيقاف إن استُنفد الحدّ."""
        s.bad = 0; s.restores += 1
        return 'restore' if s.restores <= s.max_restores else 'abort'

def ema_update(ema, tot, a=0.98):
    """متوسط متحرك لا يُسمَّم بقيمة غير متناهية (NaN واحدة كانت تجعل الخسارة المعروضة NaN إلى الأبد)."""
    if not finite(tot): return ema
    return tot if ema is None else a * ema + (1 - a) * tot
