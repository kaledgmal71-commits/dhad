# يقيس مادة المعاجم في lexicon_roots.jsonl (من full_bundle_plain.rar): عدد المواد لكل معجم، وأطوال الشروح، ونسبة التشكيل، وعيّنات. قراءة فقط.
import os, sys, json, shutil, subprocess, collections, random, re
from huggingface_hub import hf_hub_download
p = hf_hub_download('kaledgmal/nawa-data', 'full_bundle_plain.rar', repo_type='dataset', token=os.environ.get('HF_TOKEN'))
out = '/tmp/bundle'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
ok = False
for c in (['7z', 'x', '-y', '-o' + out, p], ['7zz', 'x', '-y', '-o' + out, p], ['bsdtar', '-xf', p, '-C', out]):
    if shutil.which(c[0]) and subprocess.run(c, capture_output=True).returncode == 0: ok = True; break
if not ok:
    subprocess.run(['sudo', 'apt-get', 'install', '-y', '-qq', 'unar'], capture_output=True); ok = subprocess.run(['unar', '-q', '-f', '-o', out, p], capture_output=True).returncode == 0
print('extracted', ok, flush=True)
fp = None
for d, _, fs in os.walk(out):
    for f in fs:
        if f == 'lexicon_roots.jsonl': fp = os.path.join(d, f)
DIA = re.compile('[\u064b-\u0652]')
cnt = collections.Counter(); ln = collections.defaultdict(list); dia = collections.defaultdict(list); n = 0; ex = collections.defaultdict(list); nsrc = collections.Counter()
random.seed(3)
for l in open(fp, encoding='utf-8'):
    o = json.loads(l); n += 1; nsrc[len(o['texts'])] += 1
    for k, t in o['texts'].items():
        cnt[k] += 1; ln[k].append(len(t.split()))
        letters = sum(1 for c in t if '\u0621' <= c <= '\u064a')
        if letters: dia[k].append(len(DIA.findall(t)) / letters)
        if len(ex[k]) < 3 and random.random() < 0.01 and 40 <= len(t.split()) <= 200: ex[k].append((o['r'], t))
print('مواد', n, '| توزيع عدد المعاجم لكل مادة', dict(sorted(nsrc.items())))
for k, v in cnt.most_common():
    a = sorted(ln[k]); b = sorted(dia[k])
    print('\n==', k, 'مواد', v, '| كلمات: وسيط', a[len(a) // 2], '٩٠٪', a[int(len(a) * .9)], 'أقصى', a[-1], '| تشكيل: وسيط %.2f' % b[len(b) // 2])
    for r, t in ex[k][:2]: print('  [%s] %s' % (r, t[:260].replace('\n', ' ')))
