import json, sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ilal_lib as L
f = []
def ck(c, m):
    if not c: f.append(m); print('✗', m)
good = dict(matn='م', isnad='ا', critic='الدارقطني', book='العلل', ruling='تفرد', passages=['قال: تفرَّد به يحيى بن سعيد عن محمد', 'نص آخر'], answer_idx=0, illa_verbatim='تفرد به يحيى بن سعيد')
ck(L.validate(good) is None, 'صف سليم')
ck(L.validate(dict(good, illa_verbatim='صياغة للمراجعة: تفرد')) is not None, 'يرفض صياغة المراجعة')
ck(L.validate(dict(good, illa_verbatim='نص غير موجود')) is not None, 'يرفض غير الحرفي')
ck(L.validate(dict(good, answer_idx=1)) is not None, 'يرفض مقطعًا خاطئًا')
ck(L.validate({k: v for k, v in good.items() if k != 'ruling'}) is not None, 'يرفض حقلًا ناقصًا')
ans = L.build_answer(good); s = L.score(good, ans)
ck(s['verbatim'] and s['cited_ok'] and s['exact'] and s['ruling_ok'] and not s['fabricated'], 'الجواب المرجعي يجتاز')
ck(L.score(good, '«مختلق» [1] — x\nالحكم المنقول: تفرد')['fabricated'], 'اقتباس مختلق مكشوف')
ck(L.score(good, '«نص آخر» [1] — x\nالحكم المنقول: تفرد')['fabricated'], 'اقتباس من مقطع غير المشار إليه مكشوف')
ck(not L.score(good, 'لم أجد')['responded'], 'الامتناع ليس إجابة')
ck(not L.judge(L.summarize([L.score(good, 'لم أجد')] * 100))[0] and not L.judge(L.summarize([s] * 10))[0] and L.judge(L.summarize([s] * 100))[0], 'الحكم: يفشل عند الامتناع وقلة العيّنة، ينجح عند الاستيفاء')
print('نجح' if not f else 'فشل %d' % len(f)); sys.exit(1 if f else 0)
