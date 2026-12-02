# عامل نواة المحلي: يعمل على جهاز المستخدم في الخلفية بلا توقف، يسحب أحدث شيفرة من المستودع العام، ويجهّز الشظايا الخام (محلل صرفي ومجزّئ وفحوص)
# ويرفعها إلى HF كما تفعل مهام GitHub. لا يلمس حالة الاستيعاب (حتى لا يزاحم Actions). الاستعمال: python worker.py [--once] [--selftest]
import os, sys, json, time, io, zipfile, shutil, subprocess, urllib.request, datetime as dt, traceback
HOME = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HOME, 'config.json'), encoding='utf8')) if os.path.exists(os.path.join(HOME, 'config.json')) else {}
WORK = CFG.get('work_dir', os.path.join(HOME, 'work')); REPO_ZIP = 'https://github.com/kaledgmal71-commits/dhad/archive/refs/heads/main.zip'
TOKEN = CFG.get('hf_token') or os.environ.get('HF_TOKEN'); os.makedirs(WORK, exist_ok=True)
def log(*a): print(dt.datetime.now().strftime('%H:%M:%S'), *a, flush=True)


def refresh_code():
    """ينزّل أحدث شيفرة المستودع العام (بلا git ولا حساب) إلى work/repo."""
    d = os.path.join(WORK, 'repo'); tmp = os.path.join(WORK, 'repo.new')
    data = urllib.request.urlopen(REPO_ZIP, timeout=120).read(); shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        z.extractall(tmp); top = os.path.join(tmp, z.namelist()[0].split('/')[0])
    shutil.rmtree(d, ignore_errors=True); shutil.move(top, d); shutil.rmtree(tmp, ignore_errors=True); return d


def sources(repo): return [s['id'] for s in json.load(open(os.path.join(repo, 'tools', 'data', 'sources.json'), encoding='utf8'))['sources']]


def sysinfo():
    gpu = ''
    try: gpu = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception: pass
    return {'node': os.environ.get('COMPUTERNAME') or os.uname().nodename, 'gpu': gpu, 'cpus': os.cpu_count()}


def heartbeat(msg):
    if not TOKEN: return
    try:
        from huggingface_hub import HfApi
        p = os.path.join(WORK, 'hb.json'); json.dump({'t': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'msg': msg, **sysinfo()}, open(p, 'w', encoding='utf8'), ensure_ascii=False)
        HfApi(token=TOKEN).upload_file(path_or_fileobj=p, path_in_repo='worker/%s.json' % sysinfo()['node'], repo_id='kaledgmal/nawa-data', repo_type='dataset')
    except Exception as e: log('تعذّر نبض الحياة', repr(e)[:100])


def prepare_round(repo, src, shards):
    env = dict(os.environ, HF_TOKEN=TOKEN or '', WORK=os.path.join(WORK, 'prep-' + src), BUDGET_MIN='90', PYTHONIOENCODING='utf-8')
    r = subprocess.run([sys.executable, os.path.join(repo, 'tools', 'data', 'prepare.py'), '--source', src, '--max-shards', str(shards), '--reverse'], env=env, capture_output=True, text=True, encoding='utf8', errors='replace')
    out = (r.stdout or '')[-400:] + (r.stderr or '')[-300:]; log(src, 'rc', r.returncode, out.replace('\n', ' | ')[-300:]); return r.returncode == 0


def main():
    if '--selftest' in sys.argv:
        repo = refresh_code(); log('الشيفرة نزلت إلى', repo, '| مصادر:', sources(repo), '| الجهاز:', sysinfo()); return
    if not TOKEN: log('لا يوجد رمز HF في config.json'); sys.exit(2)
    fails = 0
    while True:
        try:
            repo = refresh_code(); heartbeat('بدأت جولة'); ok_any = False
            for src in sources(repo):
                heartbeat('تجهيز ' + src); ok_any |= prepare_round(repo, src, 2)
            fails = 0 if ok_any else fails + 1
        except Exception as e:
            fails += 1; log('خطأ في الجولة:', repr(e)[:200]); traceback.print_exc()
        if '--once' in sys.argv: break
        time.sleep(min(1800, 60 * 2 ** min(fails, 5)) if fails else 30)


if __name__ == '__main__': main()
