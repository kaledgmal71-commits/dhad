# مناوب نواة: حلقة دائمة تسهر على طابور التدريب دون الاعتماد على جدولة GitHub (فهي لا تُنفَّذ بانتظام: مرة واحدة في ١٢ ساعة).
# تعمل المهمة ≤ ٥ س ٣٥ د تفحص فيها كل ٣ دقائق، ثم تُعيد إطلاق نفسها في خطوة أخيرة؛ والـconcurrency يمنع تعدّد النسخ.
# كل جولة: إن كان تدريب يعمل (GitHub أو Kaggle) انتظرت؛ وإلا حكمت على آخر ما أُرسل (نجح/فشل)، وأرسلت التالي.
# الفشل: إعادة محاولة حتى ٣، وتهدئة متصاعدة (١٠ ثم ٢٠ ثم ٤٠ ... حتى ١٨٠ د) كي لا تدور الحلقة بسرعة إذا نفدت حصة GPU الأسبوعية.
# الاستعمال: steward.py --loop <دقائق> | --once
import json, os, subprocess, sys, time, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ladder as LD

QF = 'tools/ops/queue.json'
ACTIVE_GH = ('in_progress', 'queued', 'pending', 'waiting', 'requested')
ACTIVE_KG = ('RUNNING', 'QUEUED', 'CANCEL_REQUESTED')
MAX_TRIES = 3
MAX_WAITS = 16   # ٤ أيام: حصة كاجل الأسبوعية (٣٠ س GPU) تُصفَّر نحو السبت 00:00 UTC (فجوة ٢١–٢٦/١٢ تدل)؛ المحاولات الفاشلة بلا كلفة GPU
WAIT_HOURS = 6
TICK = 180
# جدولة cron في GitHub تُسقط دورات (لم يعمل nawa-agent ٥ ساعات رغم أنه كل ٣): المناوب حيّ دائمًا فيوقظها إن طالت الفجوة.
KEEPALIVE = {'nawa-agent.yml': 4, 'nawa-selfdev.yml': 8, 'builder.yml': 8, 'nawa-tashkeel.yml': 8}   # سير العمل ← أقصى فجوة بالساعات


def utc(): return dt.datetime.now(dt.timezone.utc)
def iso(t): return t.strftime('%Y-%m-%dT%H:%M:%SZ')
def parse(s): return dt.datetime.strptime(s[:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=dt.timezone.utc)
def backoff_min(fails): return min(180, 10 * 2 ** max(0, fails - 1))


def decide(q, runs, ks, t):
    """دالة صرفة: (الطابور، تشغيلات train في GitHub، حالة كيرنل Kaggle نصًّا، الآن) → (الطابور الجديد، العنصر المطلوب إرساله أو None، ملاحظة)."""
    q = json.loads(json.dumps(q))
    if any(r.get('status') in ACTIVE_GH for r in runs): return q, None, 'تدريب يعمل في GitHub'
    if any(k in ks for k in ACTIVE_KG): return q, None, 'الكيرنل يعمل على Kaggle'
    note = ''
    r0 = q.get('running')
    if r0:   # فرغ العمل: احكم على آخر ما أُرسل
        d0 = parse(r0['dispatched'])
        cand = sorted([r for r in runs if parse(r['createdAt']) >= d0 - dt.timedelta(seconds=15)], key=lambda r: r['createdAt'])
        run = cand[0] if cand else None
        if run is None and t - d0 < dt.timedelta(minutes=8): return q, None, 'بانتظار ظهور التشغيل المُرسَل'
        # «cancelled» في GitHub ليس فشلًا بذاته (سقف ٦ ساعات يقطع المراقبة وKaggle يتمّ)؛ الفشل: failure أو غياب التشغيل أو ERROR/CANCEL على Kaggle
        failed = run is None or run.get('conclusion') == 'failure' or 'ERROR' in ks or 'CANCEL' in ks
        if failed:
            q['fails'] = q.get('fails', 0) + 1; q['hold_until'] = iso(t + dt.timedelta(minutes=backoff_min(q['fails'])))
            if r0.get('tries', 1) < MAX_TRIES:
                r0['tries'] = r0.get('tries', 1) + 1
                for k in ('dispatched', 'run_id'): r0.pop(k, None)
                q['jobs'].insert(0, r0); note = 'فشل %s فأُعيد (محاولة %d)' % (r0['id'], r0['tries'])
            else:
                r0['waits'] = r0.get('waits', 0) + 1
                if r0['waits'] <= MAX_WAITS:   # الغالب نفاد حصة GPU الأسبوعية: انتظار طويل ثم محاولات جديدة، لا إسقاط للعمل
                    r0['tries'] = 1
                    for k in ('dispatched', 'run_id'): r0.pop(k, None)
                    q['hold_until'] = iso(t + dt.timedelta(hours=WAIT_HOURS)); q['jobs'].insert(0, r0)
                    note = 'تعذّر %s بعد %d محاولات: انتظار %d س (انتظار %d/%d)' % (r0['id'], MAX_TRIES, WAIT_HOURS, r0['waits'], MAX_WAITS)
                else:
                    r0['result'] = 'failed'; q['done'] = (q['done'] + [r0])[-30:]; note = 'فشل %s نهائيًّا' % r0['id']
        else:
            q['fails'] = 0; q.pop('hold_until', None); r0['result'] = 'ok'; q['done'] = (q['done'] + [r0])[-30:]; note = 'نجح ' + r0['id']
        q['running'] = None
    hu = q.get('hold_until')
    if hu and t < parse(hu): return q, None, (note + ' | ' if note else '') + 'تهدئة حتى ' + hu
    if q['jobs']: j = q['jobs'].pop(0)
    elif q.get('perpetual'): j = json.loads(json.dumps(q['perpetual']))
    else: return q, None, (note + ' | ' if note else '') + 'الطابور فارغ'
    j['dispatched'] = iso(t); j.setdefault('tries', 1); q['running'] = j
    return q, j, (note + ' | ' if note else '') + 'إرسال ' + j['id']


# ---------- الطرف الخارجي (لا يُختبر محليًّا؛ يُفحص على التشغيل الحقيقي) ----------
def sh(*a):
    return subprocess.run(a, capture_output=True, text=True)


def gh_runs():
    """تشغيلات train.yml وingest.yml معًا: أي منها نشط يمنع الإرسال، ويُحكم على الأحدث بعد الإرسال."""
    out = []
    for wf in ('train.yml', 'ingest.yml', 'ingest-par.yml', 'prepare.yml'):
        p = sh('gh', 'run', 'list', '--workflow', wf, '--limit', '12', '--json', 'databaseId,status,conclusion,createdAt')
        try:
            if p.returncode != 0: return None
            out += json.loads(p.stdout)
        except Exception: return None
    return out


def kaggle_status():
    p = sh('kaggle', 'kernels', 'status', os.environ.get('KAGGLE_USERNAME', '') + '/nawa-lm'); s = ((p.stdout or '') + ' ' + (p.stderr or '')).replace('\n', ' ')
    if any(k in s for k in ('RUNNING', 'QUEUED', 'COMPLETE', 'ERROR', 'CANCEL')): return s
    if '404' in s or 'Not Found' in s or 'not found' in s: return 'NOTFOUND'
    return None   # خطأ شبكة/مصادقة: لا يُحكم على بيانات ناقصة


def publish(msg):
    sh('git', 'config', 'user.name', 'nawa-steward'); sh('git', 'config', 'user.email', 'steward@nawa.local')
    sh('git', 'add', QF)
    if sh('git', 'diff', '--cached', '--quiet').returncode == 0: return True
    sh('git', 'commit', '-qm', msg)
    for _ in range(4):
        if sh('git', 'push', '-q', 'origin', 'HEAD:main').returncode == 0: return True
        if sh('git', 'pull', '-q', '--rebase', 'origin', 'main').returncode != 0:
            sh('git', 'rebase', '--abort'); break
    sh('git', 'fetch', '-q', 'origin', 'main'); sh('git', 'reset', '-q', '--hard', 'origin/main')   # تعذّر الدفع: ارجع إلى المصدر وأعد الحكم في الجولة التالية
    return False


def save(q): json.dump(q, open(QF, 'w', encoding='utf8'), ensure_ascii=False, indent=1)


def read_metrics(repo):
    """مقاييس محطة التقييم: val_loss من nawa_lm.json في مستودع المستوى، ودقة التمييز من سجل builder-results. يعيد {} إن تعذّرت القراءة."""
    meta = ''
    try:
        from huggingface_hub import hf_hub_download
        meta = open(hf_hub_download(repo, 'nawa_lm.json', token=os.environ.get('HF_TOKEN'))).read()
    except Exception as e: print('تعذّرت قراءة', repo, repr(e)[:120], flush=True)
    sh('git', 'fetch', '-q', 'origin', '+builder-results:refs/remotes/origin/builder-results')
    log = sh('git', 'show', 'origin/builder-results:lm/last-log.txt').stdout
    return LD.parse_metrics(meta, log)


def ladder_step(q, q2, runs, ks, t):
    """بعد حكم decide: إن اكتمل عنصر سلّمي بنجاح يرتقي السلّم (تدريب ← تقييم ← بوّابة) ويُعاد الحكم لإرسال المحطة التالية فورًا."""
    spec = LD.load(); st = q2['ladder']
    newly = [d for d in q2['done'] if d not in q['done']]
    if not newly or not newly[-1].get('ladder') or newly[-1].get('result') != 'ok': return q2, None, None
    item = newly[-1]; m = {}
    if item['ladder']['station'] == 'eval':
        m = read_metrics(LD.repo_of(spec, item['ladder']['level']))
        if not m and st.get('eval_reads', 0) < 2:   # لا تُحكَم بوّابة على قياس ناقص: أعد التقييم مرتين ثم احكم فشلًا
            st['eval_reads'] = st.get('eval_reads', 0) + 1; q2['running'] = None; return q2, None, 'تعذّرت قراءة مقاييس التقييم؛ يُعاد'
        st['eval_reads'] = 0
    q2['ladder'], note = LD.on_done(spec, st, item, m, iso(t))
    q2['running'] = None   # أُلغي الإرسال المبني على محطة قديمة
    q2['perpetual'] = LD.next_job(spec, q2['ladder']) or q2.get('fallback')
    q3, job, n3 = decide(q2, runs, ks, t)
    return q3, job, note + ' | ' + n3


def select_skip(runs, now):
    """هل يُترك الانتقاء هذه المرة؟ نعم إن كان آخر تشغيل لا يزال جاريًا، أو انتهى في أقل من ٨ دقائق (لم يجد خامًا جديدًا)
    وعمره دون ٦ ساعات: لا فائدة من إعادته كل بضع دقائق وإحراق دقائق GitHub."""
    if not runs: return False
    r = runs[0]
    if r.get('status') in ('in_progress', 'queued', 'pending', 'waiting'): return True
    try:
        a, b = parse(r['createdAt']), parse(r['updatedAt'])
    except Exception: return False
    return (b - a).total_seconds() < 480 and (now - b).total_seconds() < 6 * 3600

def keepalive_due(runs, t, hours):
    """runs: تشغيلات سير عمل واحد [{status, createdAt}]. يُوقَظ إن لم يكن فيه تشغيل نشط وكان آخر إنشاء أقدم من hours (أو لا تشغيل)."""
    if any(r['status'] in ACTIVE_GH for r in runs): return False
    if not runs: return True
    return (t - max(parse(r['createdAt']) for r in runs)) > dt.timedelta(hours=hours)


def keepalive(t):
    for wf, h in KEEPALIVE.items():
        p = sh('gh', 'run', 'list', '--workflow', wf, '--limit', '5', '--json', 'status,createdAt')
        try: runs = json.loads(p.stdout) if p.returncode == 0 else None
        except Exception: runs = None
        if runs is None or not keepalive_due(runs, t, h): continue
        r = sh('gh', 'workflow', 'run', wf, '--ref', 'main'); print('أيقظ المناوب', wf, '(فجوة >%dس):' % h, 'أُرسل' if not r.returncode else (r.stderr or r.stdout)[-120:], flush=True)


def tick():
    sh('git', 'pull', '-q', '--rebase', 'origin', 'main')
    if utc().minute % 30 < 3:   # مرة كل نصف ساعة تقريبًا (الجولة كل ٣ دقائق)
        try: keepalive(utc())
        except Exception as e: print('خطأ في الإيقاظ:', repr(e)[:200], flush=True)
    q = json.load(open(QF, encoding='utf8')); runs = gh_runs(); ks = kaggle_status(); t = utc()
    if runs is None or ks is None: print('[%s] تعذّر قراءة الحالة (GitHub=%s Kaggle=%s)، أنتظر' % (iso(t), runs is not None, ks is not None), flush=True); return
    if 'ladder' in q:
        spec = LD.load(); q.setdefault('fallback', q.get('perpetual'))
        q['perpetual'] = LD.next_job(spec, q['ladder']) or q['fallback']   # قبل decide دائمًا: وإلا أُرسل البديل القديم عقب اكتمال عنصر
    q2, job, note = decide(q, runs, ks, t)
    if 'ladder' in q:
        q3, j3, n3 = ladder_step(q, q2, runs, ks, t)
        if n3: q2, job, note = q3, j3, n3
    print('[%s] %s | Kaggle: %s' % (iso(t), note, ks.strip()[-60:]), flush=True)
    if job is None and 'تهدئة' in note and 'ladder' in q and q['ladder'].get('station') in ('train', 'eval'):
        # GPU محجوبة (حصة/فشل): لا يُترك المعالج عاطلًا؛ تستمر محطة البيانات ريثما تنقضي التهدئة (لا تمسّ الطابور)
        # لا استيعاب لنصوص ويب جديدة (٢٦٦ مليار حرف عندنا وأكثرها خارج التخصص)؛ العمل المنتج أثناء التهدئة انتقاء ما يخدم التخصص
        # من الخام المجموع (select-domain.yml). لا يدخل في gh_runs عمدًا: انتقاؤه على معالج GitHub ولا يجوز أن يؤخّر إرسال التدريب.
        p = sh('gh', 'run', 'list', '--workflow', 'select-domain.yml', '--limit', '1', '--json', 'status,createdAt,updatedAt')
        try: busy = select_skip(json.loads(p.stdout), t)
        except Exception: busy = True
        if not busy:
            r = sh('gh', 'workflow', 'run', 'select-domain.yml', '--ref', 'main'); print('select-domain أثناء التهدئة:', 'أُرسل' if not r.returncode else (r.stderr or r.stdout)[-120:], flush=True)
    if q2 == q: return
    save(q2)
    if not publish('المناوب: ' + note): print('تعذّر دفع الطابور؛ أُعيد الحكم لاحقًا', flush=True); return
    if job:
        args = ['gh', 'workflow', 'run', job['workflow'], '--ref', 'main'] + sum([['-f', '%s=%s' % (k, v)] for k, v in job['inputs'].items()], [])
        r = sh(*args)
        if r.returncode:   # الإرسال فشل: أعد العنصر إلى رأس الطابور واهدأ ٥ دقائق
            print('تعذّر الإرسال:', (r.stderr or r.stdout)[-300:], flush=True)
            q3 = json.load(open(QF, encoding='utf8')); j = q3['running']; q3['running'] = None
            for k in ('dispatched', 'run_id'): j.pop(k, None)
            if j.get('id') != 'continue': q3['jobs'].insert(0, j)
            q3['hold_until'] = iso(utc() + dt.timedelta(minutes=5)); save(q3); publish('المناوب: تعذّر إرسال ' + job['id'])


def main():
    loop = float(sys.argv[sys.argv.index('--loop') + 1]) if '--loop' in sys.argv else 0
    end = time.time() + loop * 60
    while True:
        try: tick()
        except Exception as e: print('خطأ في الجولة:', repr(e)[:300], flush=True)
        if not loop or time.time() + TICK > end: break
        time.sleep(TICK)


if __name__ == '__main__': main()
