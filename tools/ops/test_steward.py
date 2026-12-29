# اختبار منطق المناوب (الدالة الصرفة decide) بلا شبكة. يفشل (خروج ≠ ٠) عند أي خلل.
import os, sys, json, copy, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from steward import decide, backoff_min, iso, parse, keepalive_due, select_skip, MAX_WAITS
fail = []
def check(c, m):
    if not c: fail.append(m); print('✗', m)
T = dt.datetime(2026, 11, 30, 8, 0, 0, tzinfo=dt.timezone.utc)
def ago(m): return iso(T - dt.timedelta(minutes=m))
def job(i, tries=None):
    j = dict(id=i, workflow='train.yml', inputs={'preset': 'base'})
    if tries: j['tries'] = tries
    return j
def Q(jobs=(), running=None, perpetual=True, **kw):
    q = dict(jobs=[job(x) for x in jobs], done=[], running=running, **kw)
    if perpetual: q['perpetual'] = job('continue')
    return q
def run(created, status='completed', conclusion='success'): return dict(databaseId=1, status=status, conclusion=conclusion, createdAt=created)
def disp(i, mins_ago, tries=1): j = job(i, tries); j['dispatched'] = ago(mins_ago); return j
OK = 'nawa-lm has status "KernelWorkerStatus.COMPLETE"'
# ١) خامل والطابور فيه عنصران: يُرسل الأول ويُسجَّل running
q, j, n = decide(Q(['A', 'B']), [], OK, T); check(j and j['id'] == 'A' and q['running']['id'] == 'A' and [x['id'] for x in q['jobs']] == ['B'], 'إرسال الأول')
check(q['running']['dispatched'] == iso(T) and q['running']['tries'] == 1, 'ختم الإرسال')
# ٢) تدريب يعمل في GitHub: لا إرسال ولا تغيير
for st in ('in_progress', 'queued', 'pending', 'waiting'):
    q0 = Q(['A']); q, j, n = decide(q0, [run(ago(5), st, None)], OK, T); check(j is None and q == q0, 'GitHub مشغول ' + st)
# ٣) Kaggle يعمل
for s in ('x KernelWorkerStatus.RUNNING', 'x KernelWorkerStatus.QUEUED'):
    q0 = Q(['A']); q, j, n = decide(q0, [], s, T); check(j is None and q == q0, 'Kaggle مشغول ' + s)
# ٤) أُرسل قبل ٥ دقائق ولم يظهر تشغيل: انتظر (لا حكم ولا إرسال)
q0 = Q(['B'], running=disp('A', 5)); q, j, n = decide(q0, [], OK, T); check(j is None and q == q0, 'انتظار ظهور التشغيل')
# ٥) نجح: يُحكم ok ويُرسل التالي فورًا
q0 = Q(['B'], running=disp('A', 300)); q, j, n = decide(q0, [run(ago(299))], OK, T)
check(q['done'][-1]['id'] == 'A' and q['done'][-1]['result'] == 'ok' and j['id'] == 'B' and q['fails'] == 0, 'نجاح ثم التالي')
# ٦) cancelled في GitHub (سقف ٦ ساعات) وKaggle COMPLETE: نجاح لا فشل
q, j, n = decide(q0, [run(ago(299), 'completed', 'cancelled')], OK, T); check(q['done'][-1]['result'] == 'ok' and j['id'] == 'B', 'cancelled مع اكتمال Kaggle')
# ٧) failure في GitHub: يُعاد إلى الرأس بمحاولة ٢ مع تهدئة ١٠ دقائق ولا إرسال
q, j, n = decide(q0, [run(ago(299), 'completed', 'failure')], OK, T)
check(j is None and q['jobs'][0]['id'] == 'A' and q['jobs'][0]['tries'] == 2 and 'dispatched' not in q['jobs'][0] and q['running'] is None, 'إعادة المحاولة')
check(q['fails'] == 1 and parse(q['hold_until']) == T + dt.timedelta(minutes=10), 'التهدئة الأولى ١٠ د')
# ٨) أثناء التهدئة لا إرسال، وبعدها يُرسل A بمحاولته الثانية
q0b = copy.deepcopy(q); q1, j1, n1 = decide(q0b, [run(ago(299), 'completed', 'failure')], OK, T + dt.timedelta(minutes=5)); check(j1 is None and q1 == q0b, 'التهدئة تمنع')
q2, j2, n2 = decide(q0b, [run(ago(299), 'completed', 'failure')], OK, T + dt.timedelta(minutes=11)); check(j2 and j2['id'] == 'A' and j2['tries'] == 2, 'بعد التهدئة')
# ٩) Kaggle ERROR مع نجاح GitHub: فشل
q, j, n = decide(q0, [run(ago(299))], 'x KernelWorkerStatus.ERROR', T); check(q['jobs'][0]['id'] == 'A' and q['fails'] == 1, 'ERROR فشل')
# ١٠) المحاولة الثالثة تفشل: انتظار ٦ ساعات والعمل يبقى في الرأس بلا إسقاط؛ وبعد استنفاد الانتظارات يُسجَّل failed
q0c = Q(['B'], running=disp('A', 300, tries=3), fails=2); q, j, n = decide(q0c, [run(ago(299), 'completed', 'failure')], OK, T)
check(j is None and q['jobs'][0]['id'] == 'A' and q['jobs'][0]['tries'] == 1 and q['jobs'][0]['waits'] == 1 and q['done'] == [] and q['fails'] == 3 and parse(q['hold_until']) == T + dt.timedelta(hours=6), 'انتظار طويل لا إسقاط')
r = disp('A', 300, tries=3); r['waits'] = MAX_WAITS
q0d = Q(['B'], running=r, fails=2); q, j, n = decide(q0d, [run(ago(299), 'completed', 'failure')], OK, T)
check(q['done'][-1]['result'] == 'failed' and [x['id'] for x in q['jobs']] == ['B'], 'فشل نهائي بعد استنفاد الانتظارات')
# ١١) الطابور فارغ → perpetual بنسخة جديدة؛ وبلا perpetual → لا شيء
q, j, n = decide(Q([]), [], OK, T); check(j and j['id'] == 'continue' and q['jobs'] == [] and q['perpetual']['id'] == 'continue' and 'dispatched' not in q['perpetual'], 'perpetual')
q, j, n = decide(Q([], perpetual=False), [], OK, T); check(j is None and 'فارغ' in n, 'طابور فارغ بلا perpetual')
# ١٢) سقف التهدئة ١٨٠ د
check([backoff_min(i) for i in (1, 2, 3, 4, 5, 6, 9)] == [10, 20, 40, 80, 160, 180, 180], 'سلّم التهدئة')
# ١٣) لا يُغيَّر المُدخل
q0 = Q(['B'], running=disp('A', 300)); snap = copy.deepcopy(q0); decide(q0, [run(ago(299), 'completed', 'failure')], OK, T); check(q0 == snap, 'المُدخل لم يُغيَّر')
# ١٤) تشغيل ظاهر بعد الإرسال يُحكم عليه هو لا ما قبله (تشغيل قديم فاشل قبل الإرسال لا يُحتسب)
q0 = Q(['B'], running=disp('A', 60)); q, j, n = decide(q0, [run(ago(59)), run(ago(400), 'completed', 'failure')], OK, T)
check(q['done'][-1]['result'] == 'ok', 'تشغيل قديم لا يُحتسب')
# ١٥) إيقاظ سير العمل المجدول الذي أسقطته cron: لا نشط + فجوة طويلة ⇒ يُوقَظ؛ نشط أو حديث ⇒ لا
r_old = {'status': 'completed', 'createdAt': ago(5 * 60)}; r_new = {'status': 'completed', 'createdAt': ago(30)}; r_act = {'status': 'in_progress', 'createdAt': ago(600)}
check(keepalive_due([r_old], T, 4) and keepalive_due([], T, 4), 'يُوقَظ بعد فجوة أو بلا تشغيل')
check(not keepalive_due([r_new], T, 4) and not keepalive_due([r_old, r_act], T, 4) and not keepalive_due([r_new, r_old], T, 4), 'لا يُوقَظ إن كان حديثًا أو نشطًا')
# انتقاء التخصص: لا يُعاد كل بضع دقائق حين لا يجد خامًا جديدًا
def _sr(status, start_min, dur_s): return [dict(status=status, createdAt=iso(T - dt.timedelta(minutes=start_min)), updatedAt=iso(T - dt.timedelta(minutes=start_min) + dt.timedelta(seconds=dur_s)))]
check(select_skip([], T) is False, 'لا تشغيل سابق: يُرسل')
check(select_skip(_sr('in_progress', 5, 0), T) is True, 'تشغيل جارٍ: يُترك')
check(select_skip(_sr('completed', 20, 180), T) is True, 'انتهى في ٣ دقائق قبل ٢٠ دقيقة: لا خام جديد، يُترك')
check(select_skip(_sr('completed', 60 * 7, 180), T) is False, 'مضت ٦ ساعات: يُعاد للتحقق')
check(select_skip(_sr('completed', 60 * 8, 3 * 3600), T) is False, 'تشغيل طويل (عمل فعلي): يُعاد فورًا بعد انتهائه')
check(select_skip(_sr('completed', 400, 19000), T) is False, 'تشغيل بعمل فعلي ينتهي: يُعاد')
print('نجح' if not fail else 'فشل %d' % len(fail)); sys.exit(1 if fail else 0)
