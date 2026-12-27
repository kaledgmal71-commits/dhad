# اختبار الخط كاملًا على معجم اصطناعي صغير (بلا HF وبدقيقة تدريب): يتحقق من البيانات والتدريب والتقييم والتقرير والبوابة قبل أن يُطلَق على ساعات حقيقية.
import os, sys, json, subprocess, tempfile
here = os.path.dirname(os.path.abspath(__file__)); d = tempfile.mkdtemp()
S = ['إِنَّمَا الْأَعْمَالُ بِالنِّيَّاتِ وَإِنَّمَا لِكُلِّ امْرِئٍ مَا نَوَى فَمَنْ كَانَتْ هِجْرَتُهُ إِلَى اللَّهِ وَرَسُولِهِ', 'ذَهَبَ الرَّجُلُ إِلَى الْمَسْجِدِ فَصَلَّى الظُّهْرَ مَعَ الْجَمَاعَةِ ثُمَّ رَجَعَ إِلَى بَيْتِهِ مُسْرِعًا',
     'قَالَ رَسُولُ اللَّهِ صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ مَنْ سَلَكَ طَرِيقًا يَلْتَمِسُ فِيهِ عِلْمًا سَهَّلَ اللَّهُ لَهُ طَرِيقًا إِلَى الْجَنَّةِ']
with open(d + '/lex.jsonl', 'w', encoding='utf-8') as f:
    for i in range(400):
        f.write(json.dumps({'r': 'جذر%dأب' % i, 'srcs': ['تج', 'لس'], 'texts': {'تج': 'x\n' + S[i % 3] + ' %d' % i + '\n' + S[(i + 1) % 3], 'لس': S[(i + 2) % 3] + '\nنص قصير'}}, ensure_ascii=False) + '\n')
env = dict(os.environ, SMOKE='1', LEXICON=d + '/lex.jsonl', WORK=d + '/w', RESULTS=d + '/res', MINUTES='0.3', CAP_PER_SRC='50')
r = subprocess.run([sys.executable, here + '/pipeline.py'], env=env, capture_output=True, text=True); print(r.stdout[-1800:]); print(r.stderr[-600:])
assert r.returncode == 0, 'فشل الخط'
rep = json.load(open(d + '/res/latest.json'))
for k in ('heldout_der_noend_base', 'heldout_der_noend_new', 'macro_new', 'forgetting_ref_agreement', 'gate_passed'): assert k in rep, k
assert 0 <= rep['macro_new'] <= 1 and rep['heldout_der_noend_new'], rep
# حارس الركود: (١) حلقة موقوفة لا تدرّب ولا تكتب تقريرًا (٢) ثالث ركود متتالٍ يوقف الحلقة ويسجّل السبب ولا يطلب إعادة الإطلاق
import shutil as _sh
st = d + '/st.json'; json.dump({'stopped': 'اختبار', 'runs': 9}, open(st, 'w'))
e2 = dict(env, STATE_JSON=st, RESULTS=d + '/res2', WORK=d + '/w2'); r2 = subprocess.run([sys.executable, here + '/pipeline.py'], env=e2, capture_output=True, text=True)
assert r2.returncode == 0 and 'متوقفة بحارس الركود' in r2.stdout and not os.path.exists(d + '/res2/latest.json'), r2.stdout[-400:] + r2.stderr[-300:]
json.dump({'stall': 2, 'best_macro': -0.5, 'runs': 5, 'lr': 1e-4}, open(st, 'w'))
e3 = dict(env, STATE_JSON=st, RESULTS=d + '/res3', WORK=d + '/w3'); r3 = subprocess.run([sys.executable, here + '/pipeline.py'], env=e3, capture_output=True, text=True)
assert r3.returncode == 0, r3.stdout[-400:] + r3.stderr[-400:]
rep3 = json.load(open(d + '/res3/latest.json'))
assert rep3['stall'] == 3 and rep3['stopped'] and rep3['lr_next'] == 5e-05, rep3
assert not os.path.exists(d + '/w3/next'), 'الحلقة الموقوفة لا تطلب إعادة الإطلاق'
# الاستئناف من نقطة حفظ محمَّلة من HF: النسخة المحلية يجب أن تكون قابلة للكتابة (فشل التشغيل الدائم بـPermissionError لأن shutil.copy نقل صلاحية القراءة فقط)
import ast, shutil
src = open(here + '/pipeline.py', encoding='utf-8').read()
assert 'shutil.copy(hf_hub' not in src, 'نسخ نقطة الحفظ بـshutil.copy ينقل صلاحية القراءة فقط'
fn = [n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'copy_writable'][0]
ns = {'shutil': shutil, 'os': os}; exec(ast.get_source_segment(src, fn), ns)
ro = d + '/ro.bin'; open(ro, 'wb').write(b'x'); os.chmod(ro, 0o444); ns['copy_writable'](ro, d + '/dst.bin')
assert os.stat(d + '/dst.bin').st_mode & 0o200, 'الوجهة غير قابلة للكتابة'
print('نجح'); 
