# خط تشكيل المعاجم الدائم (يعمل بلا تدخّل في GitHub Actions): بيانات من نصوص المعاجم المشكولة (مقسومة بالجذر) ← مواصلة تدريب
# المشكِّل من آخر نقطة ← قياس مستقل على جذور محجوزة مقارنةً بالمشكِّل الأصلي ← تقرير ورفع نقطة الحفظ.
# نموذج معاجم مستقل (nawa-dia-lex) يبقى المشكِّل الأصلي للفقه والحديث دون مساس: الضبط على المعاجم ينسيه مجاله (تطابق المرجع ٠٫٧٧ بعد ٨ دقائق).
# عتبة مسجَّلة قبل التشغيل: بوابة التطبيق = متوسط DER (بلا حركة آخر الكلمة) عبر المعاجم المحجوزة ≤ ١٠٪؛ تطابق المرجع يُبلَّغ كمقياس نسيان ولا يحجب.
import os, sys, json, re, random, subprocess, shutil, time, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'tools')); sys.path.insert(0, os.path.join(ROOT, 'tools', 'lm'))
import numpy as np, dia_np, diacritizer_data as DD, dia_model as M
HF = os.environ.get('HF_TOKEN'); REPO = os.environ.get('DIA_REPO', 'kaledgmal/nawa-dia-lex'); MINUTES = float(os.environ.get('MINUTES', '300'))
SMOKE = os.environ.get('SMOKE') == '1'; W = os.environ.get('WORK', '/tmp/tashkeel'); OUT = os.environ.get('RESULTS', '')   # مجلد out/agent/tashkeel في فرع النتائج
CAP = int(os.environ.get('CAP_PER_SRC', '40000')); DENS = 0.6; MINL = 25
GATE_DER = 0.10; STALL_MAX = 3   # ٣٩ جولة (٣٠٠ دقيقة) بلا تحسّن: الذاكرة تحفظ التدريب (خسارة ٠٫٠٥) والقياس المحجوز ثابت ~٠٫٣٩ مقابل ٠٫٢٤ للأصل
DIA = re.compile('[\u064b-\u0652]'); AR = re.compile('[\u0621-\u064a]')
os.makedirs(W, exist_ok=True)

def copy_writable(src, dst):
    """ينسخ المحتوى فقط ويجعل الوجهة قابلة للكتابة: shutil.copy ينقل صلاحية القراءة فقط من ذاكرة HF المؤقتة (٠٤٤٤) فيفشل الحفظ لاحقًا بـPermissionError."""
    shutil.copyfile(src, dst); os.chmod(dst, 0o644)

def lexicon():
    if os.environ.get('LEXICON'): return os.environ['LEXICON']
    from huggingface_hub import hf_hub_download
    p = hf_hub_download('kaledgmal/nawa-data', 'full_bundle_plain.rar', repo_type='dataset', token=HF)
    out = W + '/bundle'; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    run = lambda c: subprocess.run(c, capture_output=True).returncode == 0
    ok = (shutil.which('7z') and run(['7z', 'x', '-y', '-o' + out, p])) or (shutil.which('bsdtar') and run(['bsdtar', '-xf', p, '-C', out]))
    if not ok: subprocess.run(['sudo', 'apt-get', 'install', '-y', '-qq', 'unar'], capture_output=True); ok = run(['unar', '-q', '-f', '-o', out, p])
    return [os.path.join(d, x) for d, _, fs in os.walk(out) for x in fs if x == 'lexicon_roots.jsonl'][0]

def build(lex):
    train, held, seen = {}, {}, set()
    for ln in open(lex, encoding='utf-8'):
        o = json.loads(ln); h = int(hashlib.md5(o['r'].encode()).hexdigest(), 16) % 20 == 0
        for src, txt in o['texts'].items():
            for l in txt.split('\n'):
                l = l.strip()[:400]; n = len(AR.findall(l))
                if n < MINL or len(DIA.findall(l)) / n < DENS or l in seen: continue
                seen.add(l); (held if h else train).setdefault(src, []).append(l)
    rnd = random.Random(1); lines = []
    for src, ls in train.items():
        rnd.shuffle(ls); lines += ls[:CAP]
    rnd.shuffle(lines); X, Y = [], []
    for l in lines:
        x, y = DD.encode2(l)
        if len(x) < 3: continue
        X += [x, np.array([1], np.uint8)]; Y += [y, np.array([0], np.uint8)]
    X, Y = np.concatenate(X), np.concatenate(Y); np.savez(W + '/data.npz', X=X, Y=Y)
    ev = {}
    for src, ls in held.items():
        if len(ls) >= 15: rnd.shuffle(ls); ev[src] = ls[:120]
    open(W + '/val.txt', 'w', encoding='utf-8').write('\n'.join(l for ls in ev.values() for l in ls))
    print('بيانات: أسطر تدريب', len(lines), 'أحرف', int((X > 1).sum()), '| معاجم التقييم المحجوز', {k: len(v) for k, v in ev.items()}, flush=True)
    return ev

def evaluate(forward_model, ev):
    res = {}
    for src, ls in ev.items():
        X, Y = [], []
        for l in ls:
            x, y = DD.encode2(l)
            if len(x) < 3: continue
            X += [x, np.array([1], np.uint8)]; Y += [y, np.array([0], np.uint8)]
        X, Y = np.concatenate(X), np.concatenate(Y); pr, _ = dia_np.predict_conf(forward_model, X)
        L = X > 1; nxt = np.append(X[1:], 1); last = L & (nxt == 1); sel = L & ~last
        res[src] = round(float((pr[sel] != Y[sel]).mean()), 4)
    return res

def ref_agreement(m):
    import dia_train as T
    r = json.load(open(os.path.join(dia_np.BASE, 'ref.json'))); X = np.array(r['x']); Y = np.array(r['y']); pr = T.predict(m, X); L = X[:190] > 1
    return round(float((pr[:190][L] == Y[:190][L]).mean()), 4)

def main():
    api = None; state = {'runs': 0, 'best_macro': None, 'gate_passed': False}
    if HF and not SMOKE:
        from huggingface_hub import HfApi, hf_hub_download
        api = HfApi(token=HF); api.create_repo(REPO, private=True, exist_ok=True)
        try: state = json.load(open(hf_hub_download(REPO, 'state.json', token=HF)))
        except Exception: pass
    if os.environ.get('STATE_JSON'): state = json.load(open(os.environ['STATE_JSON']))   # للاختبار فقط
    if state.get('stopped'):
        print('الحلقة متوقفة بحارس الركود:', state['stopped'], '— لا تدريب حتى يُغيَّر التصميم (بيانات/نموذج/معدل)', flush=True); return
    if state.get('gate_passed'):
        print('البوابة اجتيزت سابقًا: لا مزيد من التدريب؛ مرحلة التطبيق (تشكيل كل النصوص) هي التالية', flush=True); return
    LR_NOW = state.get('lr') or float(os.environ.get('LR', '3e-4'))
    ev = build(lexicon()); base_model = dia_np.load()[0]; base = evaluate(base_model, ev)
    pre = W + '/ckpt'
    got = False
    if api:
        try:
            pick = 'best' if state.get('stall', 0) > 0 else 'ckpt'   # بعد ركود نعود إلى أفضل نقطة لا إلى آخر نقطة متدهورة
            for e in ('.npz', '.json'): copy_writable(hf_hub_download(REPO, pick + e, token=HF, force_download=True), W + '/ckpt' + e)
            got = True; print('استئناف من', pick, 'في', REPO, flush=True)
        except Exception: print('لا نقطة حفظ سابقة: البدء من أوزان المشكِّل الأصلي', flush=True)
    if not got: base_model.save(pre)
    cmd = [sys.executable, os.path.join(ROOT, 'tools', 'dia_train.py'), W + '/data.npz', pre, '--resume', pre, '--minutes', str(MINUTES), '--lr', str(LR_NOW), '--batch', '32', '--T', '128', '--val', W + '/val.txt']
    print('$', ' '.join(cmd[1:]), flush=True)
    if subprocess.run(cmd).returncode != 0: print('فشل التدريب', flush=True); sys.exit(1)
    m = M.Model.load(pre); new = evaluate(m, ev); ref = ref_agreement(m)
    macro = lambda d: round(sum(d.values()) / max(1, len(d)), 4)
    rep = {'t': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'minutes': MINUTES, 'runs': state.get('runs', 0) + 1, 'heldout_der_noend_base': base, 'heldout_der_noend_new': new,
           'macro_base': macro(base), 'macro_new': macro(new), 'forgetting_ref_agreement': ref, 'gate': {'der_max': GATE_DER}}
    rep['gate_passed'] = bool(rep['macro_new'] <= GATE_DER)
    print(json.dumps(rep, ensure_ascii=False, indent=1), flush=True)
    state.update(runs=rep['runs'], last_macro=rep['macro_new'], gate_passed=rep['gate_passed'])
    improved = state.get('best_macro') is None or rep['macro_new'] < state['best_macro']
    if improved: state['best_macro'] = rep['macro_new']; state['stall'] = 0
    else:
        state['stall'] = state.get('stall', 0) + 1; state['lr'] = LR_NOW / 2
        if state['stall'] >= STALL_MAX:
            state['stopped'] = 'ركود %d جولات متتالية دون تحسّن على أفضل %.4f (آخر %.4f، الأصل %.4f)' % (state['stall'], state['best_macro'], rep['macro_new'], rep['macro_base'])
    rep['stall'] = state.get('stall', 0); rep['lr_next'] = state.get('lr'); rep['stopped'] = state.get('stopped')
    if OUT:
        os.makedirs(OUT, exist_ok=True); open(OUT + '/latest.json', 'w', encoding='utf-8').write(json.dumps(rep, ensure_ascii=False, indent=1))
        open(OUT + '/report-%s.json' % rep['t'].replace(':', ''), 'w', encoding='utf-8').write(json.dumps(rep, ensure_ascii=False))
    if api:
        from hf_io import Uploader
        up = Uploader(api, REPO); json.dump(state, open(W + '/state.json', 'w'))
        if not up.preflight(): print('فحص الرفع المسبق فشل: لا يُحفظ الناتج', flush=True); sys.exit(6)
        ok = all(up.put(pre + e, 'ckpt' + e) for e in ('.npz', '.json'))
        if improved: ok = ok and all(up.put(pre + e, 'best' + e) for e in ('.npz', '.json'))
        up.put(W + '/state.json', 'state.json'); 
        try: api.delete_file('.preflight', repo_id=REPO)
        except Exception: pass
        if not ok: print('تعذّر رفع نقطة الحفظ', flush=True); sys.exit(6)
    if not rep['gate_passed'] and not state.get('stopped'): open(W + '/next', 'w').write('continue')   # يقرؤه سير العمل ليعيد إطلاق نفسه
if __name__ == '__main__': main()
