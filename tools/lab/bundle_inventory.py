# يجرد full_bundle_plain.rar (مسح الشاملة وحصر الجذور والأوزان) من nawa-data: يفكّه ويطبع لكل ملف الحجم وعدد السجلات وبنية الحقول وعيّنات.
import os, sys, json, subprocess, shutil, collections
from huggingface_hub import hf_hub_download
p = hf_hub_download('kaledgmal/nawa-data', 'full_bundle_plain.rar', repo_type='dataset', token=os.environ.get('HF_TOKEN'))
print('rar', os.path.getsize(p), 'bytes', flush=True)
out = '/tmp/bundle'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
def run(c):
    r = subprocess.run(c, capture_output=True, text=True); return r.returncode == 0
ok = (shutil.which('7z') and run(['7z', 'x', '-y', '-o' + out, p])) or (shutil.which('7zz') and run(['7zz', 'x', '-y', '-o' + out, p])) or (shutil.which('bsdtar') and run(['bsdtar', '-xf', p, '-C', out]))
if not ok:
    subprocess.run(['sudo', 'apt-get', 'install', '-y', '-qq', 'unar'], capture_output=True)
    ok = shutil.which('unar') and run(['unar', '-q', '-f', '-o', out, p])
print('extracted', bool(ok), flush=True)
rows = []
for d, _, fs in os.walk(out):
    for f in fs:
        fp = os.path.join(d, f); rows.append((os.path.relpath(fp, out), os.path.getsize(fp), fp))
rows.sort()
print('ملفات', len(rows), 'مجموع', sum(r[1] for r in rows), 'بايت')
ext = collections.Counter(os.path.splitext(r[0])[1] for r in rows); print('امتدادات', dict(ext))
for rel, sz, fp in rows:
    print('\n=====', rel, sz)
    try: txt = open(fp, encoding='utf-8').read()
    except Exception as e: print('غير نصي', repr(e)[:80]); continue
    ls = txt.split('\n'); print('أسطر', len(ls))
    e = os.path.splitext(rel)[1]
    if e == '.jsonl':
        keys = collections.Counter(); n = 0
        for l in ls:
            if not l.strip(): continue
            try: o = json.loads(l); n += 1
            except Exception: continue
            if isinstance(o, dict): keys.update(o.keys())
        print('سجلات', n, 'حقول', dict(keys.most_common(12)))
    elif e == '.json':
        try:
            o = json.loads(txt); print('نوع', type(o).__name__, 'حجم', len(o), ('مفاتيح ' + str(list(o)[:15])) if isinstance(o, dict) else '')
        except Exception as ex: print('json تالف', repr(ex)[:80])
    for l in ls[:6]: print('  |', l[:420])
