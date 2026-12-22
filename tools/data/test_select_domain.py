# اختبار الانتقاء بلا شبكة: شظيتان خام (فقه + رياضة)، يُقبل الفقه فقط، ويستأنف دون إعادة المنجَز.
import os, sys, gzip, json, tempfile, subprocess
H = os.path.dirname(os.path.abspath(__file__)); fail = []
def chk(c, m):
    if not c: fail.append(m); print('فشل:', m)
fiqh = 'قال الفقهاء إن الصلاة مستحبة وإن الزكاة فرض، واختلف المذهب الحنفي والشافعي في الاجتهاد والفتوى، وأجمع المجتهد على أن الاجماع حجة، وفي التفسير والقراءات والتجويد كلام طويل، وقلنا ذلك ' * 6
sport = 'فاز الفريق بالمباراة أمس بهدفين مقابل هدف واحد في الشوط الثاني بعد أداء رائع من اللاعبين وحضور جماهيري كبير في الاستاد وتأهل الفريق إلى الدور القادم من البطولة ' * 6
with tempfile.TemporaryDirectory() as d:
    os.makedirs(d + '/data/c4_ar')
    for n in ('a.jsonl.gz', 'b.jsonl.gz'):
        with gzip.open(d + '/data/c4_ar/' + n, 'wt', encoding='utf8') as f:
            for t in (fiqh, sport, sport, fiqh + ' ' + n): f.write(json.dumps({'text': t, 'q': 0.9, 'src': 'c4_ar'}, ensure_ascii=False) + '\n')
    env = dict(os.environ, SEL_LOCAL=d)
    r = subprocess.run([sys.executable, H + '/select_domain.py', 'c4_ar'], env=env, capture_output=True, text=True); chk(r.returncode == 0, r.stderr[-300:])
    dn = json.load(open(d + '/sel/c4_ar/_done.json')); chk(dn['read'] == 8 and dn['kept'] == 4, 'قُرئ ٨ وقُبل ٤: %s' % {k: dn[k] for k in ('read', 'kept')})
    rows = [json.loads(l) for l in gzip.open(d + '/sel/c4_ar/a.jsonl.gz', 'rt', encoding='utf8')]; chk(len(rows) == 2 and all('dens' in x for x in rows), 'المقبول فقه فقط')
    r2 = subprocess.run([sys.executable, H + '/select_domain.py', 'c4_ar'], env=env, capture_output=True, text=True); chk('بقي 0' in r2.stdout, 'الاستئناف لا يعيد المنجَز: ' + r2.stdout[-120:])
    chk(subprocess.run([sys.executable, H + '/select_domain.py', 'fineweb2_arz'], env=env, capture_output=True, text=True).stdout.count('لا انتقاء') == 1, 'off لا يُنتقى')
print('نجح' if not fail else 'فشل %d' % len(fail)); sys.exit(1 if fail else 0)
