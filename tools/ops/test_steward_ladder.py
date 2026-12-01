# تكامل المناوب مع السلّم بلا شبكة: يحاكي جولات متتابعة (تدريب ← تقييم ← بوّابة ← المستوى التالي) بتشغيلات GitHub مزيّفة.
import os, sys, json, copy, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steward as S, ladder as L
fail = []
def NS():
    s = L.new_state(); s['station'] = 'train'; return s   # اختبارات المحطات اللاحقة تبدأ من التدريب
def check(c, m):
    if not c: fail.append(m); print('✗', m)
T = dt.datetime(2026, 12, 1, 8, 0, 0, tzinfo=dt.timezone.utc)
OK = 'x KernelWorkerStatus.COMPLETE'
def run(t): return dict(databaseId=1, status='completed', conclusion='success', createdAt=S.iso(t))
def step(q, t, runs):
    """جولة واحدة كما في tick (دون إدخال/إخراج)."""
    spec = L.load(); q = copy.deepcopy(q); q.setdefault('fallback', q.get('perpetual'))
    if q.get('running') is None: q['perpetual'] = L.next_job(spec, q['ladder']) or q['fallback']
    q2, job, note = S.decide(q, runs, OK, t)
    q3, j3, n3 = S.ladder_step(q, q2, runs, OK, t)
    if n3: q2, job, note = q3, j3, n3
    return q2, job, note
q = {'jobs': [], 'done': [], 'running': None, 'perpetual': {'id': 'continue', 'workflow': 'train.yml', 'inputs': {}}, 'ladder': NS()}
# ١) أول جولة: يُرسل تدريب م١
q, j, n = step(q, T, []); check(j and j['id'] == 'L1-train', 'إرسال تدريب م١')
# ٢) بعد ٣٠٠ د ينجح التدريب: يُرسل تقييم م١ فورًا (لا تدريب مكرَّر)
t = T + dt.timedelta(minutes=300); q, j, n = step(q, t, [run(T + dt.timedelta(seconds=20))]); check(j and j['id'] == 'L1-eval' and q['ladder']['station'] == 'eval', 'تقييم فورًا: ' + n)
# ٣) التقييم ينجح لكن المقاييس غائبة: لا ارتقاء ولا حكم؛ في الجولة التالية يُعاد إرسال التقييم
S.read_metrics = lambda repo: {}
t2 = t + dt.timedelta(minutes=60); q, j, n = step(q, t2, [run(t + dt.timedelta(seconds=20))]); check(j is None and q['ladder']['level'] == 1 and q['ladder']['eval_reads'] == 1 and q['running'] is None, 'قياس ناقص لا يُحكم عليه: ' + n)
t2b = t2 + dt.timedelta(minutes=3); q, j, n = step(q, t2b, [run(t + dt.timedelta(seconds=20))]); check(j and j['id'] == 'L1-eval', 'إعادة إرسال التقييم: ' + n)
# ٤) مقاييس سليمة: ارتقاء إلى م٢ وإرسال تدريبه
S.read_metrics = lambda repo: {'val_loss': 2.0, 'pair_acc_Q': 0.99, 'pair_acc_H': 0.98}
t3 = t2b + dt.timedelta(minutes=60); q, j, n = step(q, t3, [run(t2b + dt.timedelta(seconds=20))])
check(j and j['id'] == 'L2-data-1' and j['workflow'] == 'ingest-par.yml' and q['ladder']['level'] == 2 and q['ladder']['thresholds'].get('pair_acc_Q_min') == 0.98, 'ارتقاء إلى م٢ ثم بيانات: ' + n)
t3b = t3 + dt.timedelta(minutes=40); q, j, n = step(q, t3b, [run(t3 + dt.timedelta(seconds=20))]); check(j and j['id'] == 'L2-data-2', 'جرعة بيانات ثانية: ' + n)
t3p = t3b + dt.timedelta(minutes=40); q, j, n = step(q, t3p, [run(t3b + dt.timedelta(seconds=20))]); check(j and j['id'] == 'L2-prep', 'ثم تجهيز: ' + n)
t3c = t3p + dt.timedelta(minutes=40); q, j, n = step(q, t3c, [run(t3p + dt.timedelta(seconds=20))]); check(j and j['id'] == 'L2-train', 'ثم تدريب م٢: ' + n)
check(j['inputs']['init_repo'] == 'kaledgmal/nawa-L1' and j['inputs']['hf_repo'] == 'kaledgmal/nawa-L2', 'م٢ يبدأ من أوزان م١ ويحفظ باسمه')
t3 = t3c
# ٥) فشل تقني (failure) لا يُرقّي ولا يُقدّم المحطة
q0 = copy.deepcopy(q); t4 = t3 + dt.timedelta(minutes=200); q, j, n = step(q, t4, [dict(run(t3 + dt.timedelta(seconds=20)), conclusion='failure')])
check(q['ladder']['level'] == 2 and q['ladder']['station'] == 'train' and q['jobs'] and q['jobs'][0]['id'] == 'L2-train', 'فشل تقني لا يقدّم السلّم')
print('نجح' if not fail else 'فشل %d' % len(fail)); sys.exit(1 if fail else 0)
