import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import parser_data as P
ents = {'حال_الراوي': [('راوٍ %d بن فلان' % i,) for i in range(300)], 'معجم': [('لسان العرب', 'جذر%d' % i) for i in range(100)], 'تخريج': [('إنما الأعمال بالنيات %d' % i,) for i in range(100)], 'أقوال_النقاد': [('زيد %d' % i,) for i in range(100)]}
tr, ts, tu = P.make(ents); assert len(tr) > 1000 and len(ts) == len(tu) > 20, (len(tr), len(ts), len(tu))
heldp = {p for _, p, _ in ts}; assert not heldp & {p for _, p, _ in tr}, 'تسرّب كيانات المحجوز إلى التدريب'
parse = P.regex_parser(); ok = sum(parse(q) == p for q, p, _ in ts); ou = sum(parse(q) == p for q, p, _ in tu)
assert ok >= len(ts) * 0.9 and ou <= len(tu) * 0.1, (ok, ou, len(ts))
print('بيانات المحلِّل: نجحت | تدريب', len(tr), '| قوالب مرئية', ok, '/', len(ts), '| غير مرئية', ou, '/', len(tu))
