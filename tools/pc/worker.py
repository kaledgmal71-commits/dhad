# عامل تدريب نواة على حاسوب المستخدم (بطاقة NVIDIA): يعمل بلا توقف، ويتحدّث من main قبل كل جولة، ويستأنف من نقطة حفظ محلية.
# جولات زمنية قصيرة (train.py يُنهي نفسه بعد chunk_hours) ؛ نقطة الحفظ تبقى على القرص، ولا يُرفع إلى Hugging Face إلا كل upload_every_h ساعة
# (كل رفع لـ last.pt نسخة LFS جديدة تُحسب من الحصة)، ثم يُضغط تاريخ المستودع إن كان هذا الجهاز كاتبه الوحيد.
# يُكتب حال العامل في pc-status.json داخل المستودع ليراه المناوب ونواة. التوكن في ملف محلي token.txt لا يخرج من الجهاز.
import os, sys, json, time, subprocess, urllib.request, zipfile, shutil, ctypes, datetime, platform

HOME = os.environ.get('NAWA_PC_HOME') or os.path.join(os.path.expanduser('~'), 'nawa-pc')
ZIP = os.environ.get('NAWA_PC_ZIP', 'https://github.com/kaledgmal71-commits/dhad/archive/refs/heads/main.zip')
CODE = os.path.join(HOME, 'code'); OUT = os.path.join(HOME, 'ckpt'); LOG = os.path.join(HOME, 'worker.log')
os.makedirs(HOME, exist_ok=True)

def log(*a):
    line = datetime.datetime.utcnow().strftime('%Y-%m-%d %H:%M:%SZ ') + ' '.join(str(x) for x in a)
    print(line, flush=True)
    try: open(LOG, 'a', encoding='utf-8').write(line + '\n')
    except Exception: pass

def plan(vram_gb):
    """(mb, acc) لحجم دفعة فعّال ≈ ٤٠ مثل كاجل، بحسب ذاكرة البطاقة؛ None إن لم تكفِ."""
    for need, mb in ((15, 10), (11, 6), (8, 4), (6, 2), (4, 1)):
        if vram_gb >= need: return mb, max(1, round(40 / mb))
    return None

def idle_seconds():
    """ثوانٍ منذ آخر إدخال من فأرة أو لوحة مفاتيح (ويندوز). خارج ويندوز: كبيرة جدًّا (لا انتظار)."""
    if platform.system() != 'Windows': return 10 ** 9
    try:
        class LII(ctypes.Structure): _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]
        li = LII(); li.cbSize = ctypes.sizeof(li); ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
        return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0
    except Exception: return 10 ** 9

def gpu_busy(limit=25):
    """تطبيق آخر يستعمل البطاقة (لعبة بيد تحكم لا تُحسب في خمول الفأرة، أو فيديو)."""
    try:
        o = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=20).stdout.strip().splitlines()[0]
        return float(o) >= limit
    except Exception: return False

def wait_for_away(minutes, sleep=time.sleep):
    """وضع «وأنت بعيد فقط»: لا يبدأ الجولة إلا بعد minutes دقيقة بلا إدخال وبطاقة غير مشغولة بغير العامل."""
    if not minutes: return
    said = False
    while idle_seconds() < minutes * 60 or gpu_busy():
        if not said: log('بانتظار غيابك (', minutes, 'دقائق بلا لمس) لبدء التدريب'); said = True
        sleep(15)

def run_proc(cmd, env, logf, idle_min, poll=5):
    """يشغّل التدريب ويوقفه فور عودتك (إدخال خلال ٢٠ ثانية): يحرّر البطاقة بلا إغلاق شيء. يُرجع رمز الخروج أو 'paused'."""
    proc = subprocess.Popen(cmd, env=env, stdout=logf, stderr=subprocess.STDOUT)
    while True:
        try: return proc.wait(timeout=poll)
        except subprocess.TimeoutExpired: pass
        if idle_min and idle_seconds() < 20:
            proc.terminate()
            try: proc.wait(30)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()
            log('عدتَ إلى الجهاز: أُوقف التدريب مؤقتًا (آخر نقطة حفظ تبقى)'); return 'paused'

def oom_cap():
    """سقف حجم الدفعة بعد انهيار ذاكرة سابق على هذا الجهاز (يُحفظ في ملف فيبقى بعد إعادة التشغيل)."""
    try: return int(open(os.path.join(HOME, 'mb_cap.txt'), encoding='utf-8').read().strip())
    except Exception: return None

def apply_cap(p, cap):
    if not p or not cap or cap >= p[0]: return p
    return cap, max(1, round(40 / cap))

def oom_in_log(path=None):
    path = path or os.path.join(HOME, 'train.log')
    try:
        with open(path, 'rb') as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 6000)); tail = f.read().decode('utf-8', 'ignore')
        return 'out of memory' in tail.lower()
    except Exception: return False

def gpu():
    try:
        o = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=30).stdout.strip().splitlines()[0]
        n, m = [x.strip() for x in o.rsplit(',', 1)]; return n, float(m) / 1024
    except Exception: return None

def autostart_text(pyexe, home):
    """ملف بدء تلقائي عند تسجيل الدخول (مجلد Startup لا يحتاج صلاحية مدير، بخلاف schtasks). ASCII فقط."""
    w = home + '\\worker.py'
    return ('@echo off\r\nif not "%1"=="min" (start "" /min cmd /c "%~f0" min & exit /b)\r\ncd /d "' + home + '"\r\n'
            'powershell -NoProfile -Command "Invoke-WebRequest -UseBasicParsing https://raw.githubusercontent.com/kaledgmal71-commits/dhad/main/tools/pc/worker.py -OutFile \'' + w + '\'"\r\n'
            ':loop\r\n"' + pyexe + '" "' + w + '"\r\ntimeout /t 60 /nobreak >nul\r\ngoto loop\r\n')

def ensure_autostart():
    if platform.system() != 'Windows' or not os.environ.get('APPDATA'): return
    try:
        d = os.path.join(os.environ['APPDATA'], 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup'); p = os.path.join(d, 'nawa-pc.bat')
        txt = autostart_text(sys.executable, HOME)
        if not os.path.exists(p) or open(p, 'rb').read().decode('ascii', 'ignore') != txt:
            open(p, 'wb').write(txt.encode('ascii', 'ignore')); log('سُجّل البدء التلقائي عند تسجيل الدخول')
    except Exception as e: log('تعذّر تسجيل البدء التلقائي:', repr(e)[:120])

def keep_awake():
    if platform.system() == 'Windows':
        try: ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)   # يمنع نوم النظام ما دام العامل يعمل، دون تغيير إعدادات الطاقة
        except Exception: pass

def py(*a, **k): return subprocess.run([sys.executable, *a], **k)

def ensure_torch():
    try:
        if py('-c', 'import torch,sys; sys.exit(0 if torch.cuda.is_available() else 1)', capture_output=True).returncode == 0: return True
    except Exception: pass
    for tag in ('cu128', 'cu126', 'cu118'):
        log('تثبيت torch', tag)
        py('-m', 'pip', 'install', '--upgrade', '-q', 'torch', '--index-url', 'https://download.pytorch.org/whl/' + tag)
        if py('-c', 'import torch,sys; sys.exit(0 if torch.cuda.is_available() else 1)', capture_output=True).returncode == 0: log('torch يرى البطاقة (', tag, ')'); return True
    return False

def ensure_libs():
    if py('-c', 'import numpy,tokenizers,huggingface_hub', capture_output=True).returncode != 0:
        py('-m', 'pip', 'install', '-q', 'numpy', 'tokenizers<1', 'huggingface_hub', 'datasets', 'zstandard')

def fetch_code():
    """يحدّث الشيفرة من main (يبقى آخر إصدار سليم إن تعذّر الاتصال)."""
    try:
        data = urllib.request.urlopen(ZIP, timeout=120).read(); tmp = CODE + '.new'; shutil.rmtree(tmp, ignore_errors=True)
        zipfile.ZipFile(__import__('io').BytesIO(data)).extractall(tmp)
        inner = os.path.join(tmp, os.listdir(tmp)[0])
        if not os.path.exists(os.path.join(inner, 'tools', 'lm', 'train.py')): raise RuntimeError('الأرشيف ناقص')
        shutil.rmtree(CODE, ignore_errors=True); shutil.move(inner, CODE); shutil.rmtree(tmp, ignore_errors=True)
        return True
    except Exception as e:
        log('تعذّر تحديث الشيفرة:', repr(e)[:160]); return os.path.exists(os.path.join(CODE, 'tools', 'lm', 'train.py'))

def load_job():
    p = os.environ.get('NAWA_PC_JOB') or os.path.join(CODE, 'tools', 'pc', 'job.json')
    return json.load(open(p, encoding='utf-8'))

def token():
    t = os.environ.get('HF_TOKEN')
    if t: return t.strip()
    p = os.path.join(HOME, 'token.txt')
    return open(p, encoding='utf-8').read().strip() if os.path.exists(p) else ''

def api_of(tok):
    from huggingface_hub import HfApi
    return HfApi(token=tok)

def pull_if_missing(api, repo, tok):
    """جهاز جديد أو قرص نُظّف: يبدأ من آخر نقطة حفظ مرفوعة إن وُجدت."""
    if os.path.exists(os.path.join(OUT, 'last.pt')): return
    try:
        from huggingface_hub import hf_hub_download
        os.makedirs(OUT, exist_ok=True)
        hf_hub_download(repo, 'last.pt', token=tok, local_dir=OUT); log('استُعيدت نقطة الحفظ من', repo)
    except Exception: log('لا نقطة حفظ سابقة في', repo, '— يبدأ من أوزان البداية')

def local_step():
    p = os.path.join(OUT, 'status.json')
    try: return json.load(open(p, encoding='utf-8')).get('step', 0)
    except Exception: return 0

def report(api, repo, extra):
    if not api: return
    try:
        g = gpu(); st = dict(extra, at=datetime.datetime.utcnow().isoformat() + 'Z', gpu=(g[0] if g else None), vram_gb=(round(g[1], 1) if g else None), step=local_step(), host=platform.node()[:20])
        p = os.path.join(HOME, 'pc-status.json'); json.dump(st, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
        api.upload_file(path_or_fileobj=p, path_in_repo='pc-status.json', repo_id=repo)
    except Exception as e: log('تعذّر رفع الحال:', repr(e)[:120])

def upload(api, repo, squash):
    try:
        for f in ('last.pt', 'nawa_lm.npz', 'status.json', 'tokenizer.json'):
            p = os.path.join(OUT, f)
            if os.path.exists(p): api.upload_file(path_or_fileobj=p, path_in_repo=f, repo_id=repo); log('رُفع', f)
        if squash:
            api.super_squash_history(repo_id=repo); log('ضُغط تاريخ', repo)
        return True
    except Exception as e:
        log('تعذّر الرفع (تبقى نقطة الحفظ المحلية، ويُعاد لاحقًا):', repr(e)[:200]); return False

def chunk(job, tok, mb, acc):
    env = dict(os.environ, DATA=os.path.join(HOME, 'data'), OUT=OUT, PRESET=job['preset'], HOURS=str(job['chunk_hours']), HF_TOKEN=tok, HF_REPO=job['hf_repo'],
               MUON=str(job.get('muon', '')), SFT=('1' if job.get('sft') else ''), INIT_REPO=job.get('init_repo', ''), MAX_STEPS=str(job.get('max_steps', '') or ''),
               MB=str(mb), ACC=str(acc), NO_UPLOAD='1', SAVE_EVERY=str(job.get('save_every_s', 600)), PYTHONIOENCODING='utf-8')
    if os.environ.get('NAWA_PC_MAXSTEPS'): env['MAX_STEPS'] = os.environ['NAWA_PC_MAXSTEPS']
    if not job.get('sft'): env.pop('SFT', None)
    os.makedirs(env['DATA'], exist_ok=True); os.makedirs(OUT, exist_ok=True)
    log('جولة تدريب: preset', job['preset'], 'mb', mb, 'acc', acc, 'ساعات', job['chunk_hours'])
    with open(os.path.join(HOME, 'train.log'), 'a', encoding='utf-8') as f:
        return run_proc([sys.executable, os.path.join(CODE, 'tools', 'lm', 'train.py')], env, f, job.get('idle_only_minutes', 0))

def cycle(once=False, allow_cpu=False):
    keep_awake()
    if not fetch_code(): log('لا شيفرة'); return 'no-code'
    job = load_job(); tok = token()
    if not job.get('enabled', True): log('الوظيفة معطّلة في job.json'); return 'disabled'
    g = gpu(); p = apply_cap(plan(g[1]), oom_cap()) if g else None
    if not p and allow_cpu: p = (1, 1)
    if not p: log('لا بطاقة NVIDIA كافية (٤ جيجا فأكثر):', g); return 'no-gpu'
    if not tok: log('لا توكن: ضعه في', os.path.join(HOME, 'token.txt')); return 'no-token'
    api = api_of(tok)
    wait_for_away(job.get('idle_only_minutes', 0))
    pull_if_missing(api, job['hf_repo'], tok)
    rc = chunk(job, tok, *p)
    if rc not in (0, 'paused') and oom_in_log() and p[0] > 1:
        cap = max(1, p[0] // 2); open(os.path.join(HOME, 'mb_cap.txt'), 'w', encoding='utf-8').write(str(cap)); log('انهارت الذاكرة: خفض الدفعة إلى', cap)
    st = {'rc': rc, 'chunk_hours': job['chunk_hours']}
    stamp = os.path.join(HOME, 'last_upload')
    due = (not os.path.exists(stamp)) or (time.time() - os.path.getmtime(stamp) > job.get('upload_every_h', 12) * 3600)
    if rc in (0, 'paused') and (due or os.environ.get('NAWA_PC_FORCE_UPLOAD')):
        if upload(api, job['hf_repo'], job.get('squash_after_upload', False)): open(stamp, 'w').write(str(time.time())); st['uploaded'] = True
    report(api, job['hf_repo'], st)
    return rc

def main():
    once = '--once' in sys.argv; allow_cpu = '--allow-cpu' in sys.argv
    if not once and '--no-setup' not in sys.argv:
        ensure_libs()
        if not ensure_torch(): log('تعذّر تثبيت torch بدعم البطاقة؛ حدّث تعريف NVIDIA ثم أعد التشغيل'); time.sleep(3600)
    if not once: ensure_autostart()
    fails = 0
    while True:
        try: rc = cycle(once, allow_cpu)
        except Exception as e: log('خطأ في الجولة:', repr(e)[:300]); rc = 99
        if once: return 0 if rc in (0, 'disabled', 'paused') else 1
        if rc in (0, 'paused'): fails = 0; continue
        if rc in ('disabled', 'no-gpu', 'no-token', 'no-code'): time.sleep(900); continue
        fails += 1; wait = 300 if fails < 3 else 3600; log('فشلت الجولة (رمز', rc, ') — انتظار', wait, 'ثانية'); time.sleep(wait)

if __name__ == '__main__': main()
