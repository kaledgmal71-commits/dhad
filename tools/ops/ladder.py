# سلّم الترقي: منطق صرف (بلا شبكة) يحدّد المهمة التالية ويحكم على المستوى ويرتقي به. يستعمله steward.py ويُختبر بـtest_ladder.py.
# المحطات لكل مستوى: train ← eval ← judge. العتبات تُسجَّل في الحالة قبل تشغيل المستوى (تسجيل مسبق) ولا تُعدَّل بعد رؤية النتيجة.
import json, math, os, re

LF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ladder.json')


def load(): return json.load(open(LF, encoding='utf8'))


def new_state(): return {'level': 1, 'station': 'prep', 'data_done': 0, 'features': [], 'history': [], 'thresholds': {}, 'attempts': {}, 'best': {}}


def level_def(spec, n):
    for l in spec['levels']:
        if l['id'] == n: return l
    return None


def open_level(spec, st):
    """أول مستوى ≥ الحالي كل ما يحتاجه من ميزات مبنيّ؛ ويعيد (المستوى، قائمة المحجوب بالميزات)."""
    blocked = []
    for l in sorted(spec['levels'], key=lambda x: x['id']):
        if l['id'] < st['level']: continue
        miss = [f for f in l.get('needs', []) if f not in st['features']]
        if not miss: return l, blocked
        blocked.append({'level': l['id'], 'needs': miss})
    return None, blocked


def repo_of(spec, n):
    """مستودع أوزان المستوى: المفتاح repo في المستوى يتقدّم على البادئة (يلزم حين يتلف مستودع المستوى القديم فيُبنى في مستودع جديد)."""
    for l in spec['levels']:
        if l['id'] == n and l.get('repo'): return l['repo']
    return spec['repo_prefix'] + str(n)


def next_job(spec, st):
    """المهمة المطلوب إرسالها الآن، أو None إن لم يُفتح مستوى (فيستمر التدريب الدائم القديم)."""
    l, _ = open_level(spec, st)
    if l is None: return None
    if st.get('stuck') and st['stuck'].get('level') == l['id']: return None   # تعثّر للتدخل: لا إعادة إطلاق عمياء (٣٠ محاولة دارت على جولات بلا أثر)
    if l['id'] != st['level']: st['level'] = l['id']; st['station'] = 'prep'; st['data_done'] = 0   # لا محطة استيعاب: عندنا فائض مجموع ينتقيه select-domain في الخلفية
    if st['station'] == 'prep':   # محطة التجهيز: عتاد نواة على الشظايا الخام قبل التدريب
        return {'id': 'L%d-prep' % l['id'], 'workflow': 'prepare.yml', 'inputs': {}, 'ladder': {'level': l['id'], 'station': 'prep'}}
    if st['station'] == 'data':   # محطة البيانات: جرعات استيعاب (المصدر الأقل استيعابًا بوزنه) قبل تدريب المستوى
        return {'id': 'L%d-data-%d' % (l['id'], st.get('data_done', 0) + 1), 'workflow': 'ingest-par.yml', 'inputs': {}, 'ladder': {'level': l['id'], 'station': 'data'}}
    ins = {k: str(v) for k, v in l['train'].items()}
    repo = repo_of(spec, l['id'])
    if st['station'] == 'train':
        prev = st.get('last_repo')   # آخر مستوى اجتاز البوّابة فعلًا (المتخطَّى المحجوب لا مستودع له)
        ins.setdefault('init_repo', prev or ins.get('init_repo', ''))
        if not ins.get('init_repo'): ins.pop('init_repo', None)
        ins['hf_repo'] = repo
        return {'id': 'L%d-train' % l['id'], 'workflow': 'train.yml', 'inputs': ins, 'ladder': {'level': l['id'], 'station': 'train'}}
    if l.get('eval_sft'):   # تقييم الضبط المسنود على المحجوز بالتفكيك المقيَّد بالنسخ (e10، وهو ما سيُخدَم؛ والحرّ e9 ثابت 0.71 عبر ست تقييمات): أوزان المستوى نفسه، بلا تدريب ولا حفظ
        return {'id': 'L%d-eval' % l['id'], 'workflow': 'train.yml', 'inputs': {'preset': ins.get('preset', 'base'), 'hours': '0.5', 'init_repo': repo, 'hf_repo': 'kaledgmal/nawa-eval', 'sft': '1', 'lab': '/kaggle/working/dhad/tools/lab/e10_constrained_eval.py'}, 'ladder': {'level': l['id'], 'station': 'eval'}}
    return {'id': 'L%d-eval' % l['id'], 'workflow': 'train.yml', 'inputs': {'preset': ins.get('preset', 'base'), 'hours': '0.1', 'centuries': '0300AH', 'init_repo': repo, 'hf_repo': 'kaledgmal/nawa-lm-lab', 'lab': '/kaggle/working/dhad/tools/lab/e5_nb1.py'}, 'ladder': {'level': l['id'], 'station': 'eval'}}


def register_thresholds(spec, prev_metrics, nxt=None):
    """عتبات المستوى التالي من مقاييس سابقه: الخسارة تتحسن بنسبة delta على الأقل، ودقة التمييز لا تنزل أكثر من الهامش."""
    if nxt and nxt.get('eval_sft'): return dict(nxt['eval_sft'])   # عتبات الضبط ثابتة في تعريف المستوى (مسجَّلة قبل التشغيل)
    if not prev_metrics: return {}
    t = {}
    # الخسارة لا تُقارَن إلا إن بقيت بيانات التحقق نفسها (comparable_val في تعريف المستوى)؛ وإلا يُكتفى بالمقاييس المجمَّدة
    if 'val_loss' in prev_metrics and nxt and nxt.get('comparable_val'): t['val_loss_max'] = round(prev_metrics['val_loss'] * (1 - spec['delta']['val_loss']), 4)
    for k in ('pair_acc_Q', 'pair_acc_H'):
        if k in prev_metrics: t[k + '_min'] = round(prev_metrics[k] - spec['delta']['pair_acc_floor_drop'], 4)
    return t


def judge(thr, m):
    """(نجح؟، أسباب). مقياس مطلوب غائب = فشل (لا نجاح بلا قياس)."""
    why = []
    for key, v in thr.items():
        name, kind = key.rsplit('_', 1)
        if name not in m: why.append('غاب ' + name); continue
        if isinstance(m[name], float) and not math.isfinite(m[name]): why.append('%s غير متناهٍ (%s)' % (name, m[name])); continue
        if kind == 'max' and not m[name] <= v: why.append('%s=%s>%s' % (name, m[name], v))
        if kind == 'min' and not m[name] >= v: why.append('%s=%s<%s' % (name, m[name], v))
    return (not why), why


def plain_log(text):
    """سجل كاجل المحفوظ في builder-results قائمة JSON من {"stream_name","data"}: تُحذف عنه الهروبات (\\") فلا يُقرأ سطر «نتيجة التجربة» منه
    (كان الحكم يسجّل «غاب sft_faithful» دائمًا). يعيد النص العادي المتصل؛ وإن لم يكن بتلك الصيغة يعيده كما هو."""
    parts = []
    for ln in (text or '').splitlines():
        ln = ln.strip().lstrip(',').lstrip('[').rstrip(']').rstrip(',')
        if ln.startswith('{') and '"data"' in ln:
            try: d = json.loads(ln); parts.append(d.get('data') or '')
            except Exception: pass
    return ''.join(parts) if parts else (text or '')


def parse_metrics(meta_json, log_text):
    """يستخرج المقاييس: val_loss من nawa_lm.json، ودقة التمييز من سطر «نتيجة التجربة ٥» في السجل."""
    m = {}
    log_text = plain_log(log_text)
    try:
        v = json.loads(meta_json).get('val_loss')
        if isinstance(v, (int, float)) and math.isfinite(v): m['val_loss'] = float(v)
    except Exception: pass
    for ln in (log_text or '').splitlines():
        k10 = ln.find('نتيجة التجربة ١٠')
        if k10 >= 0:   # التفكيك المقيَّد: faithful/responded/... هنا للمقيَّد، وraw_faithful للحرّ مرجعًا
            try:
                d10 = json.loads(ln[k10 + len('نتيجة التجربة ١٠'):].strip()); a = d10.get('all', {})
                for k in ('faithful', 'responded', 'source_ok', 'abstained'):
                    if k in a: m['sft_' + k] = a[k]
                if 'raw_faithful' in a: m['sft_raw_faithful'] = a['raw_faithful']
                if 'key_hit' in d10.get('locate', {}): m['sft_locate_key_hit'] = round(d10['locate']['key_hit'], 4)
                if 'first5' in d10.get('continue', {}): m['sft_continue_first5'] = round(d10['continue']['first5'], 4)
            except Exception: pass
            continue
        k9 = ln.find('نتيجة التجربة ٩')
        if k9 >= 0:
            try:
                a = json.loads(ln[k9 + len('نتيجة التجربة ٩'):].strip()).get('all', {})
                for k in ('faithful', 'responded', 'source_ok', 'abstained'):
                    if k in a: m['sft_' + k] = a[k]
            except Exception: pass
            continue
        i = ln.find('نتيجة التجربة ٥')
        if i < 0: continue
        try: d = json.loads(ln[i + len('نتيجة التجربة ٥'):].strip())
        except Exception: continue
        g = d.get('grounded_pair', {})
        if 'Q_pair' in g: m['pair_acc_Q'] = g['Q_pair']['acc']
        if 'H_pair' in g: m['pair_acc_H'] = g['H_pair']['acc']
    return m


MAX_ATTEMPTS = 3


def on_done(spec, st, item, metrics, t):
    """يُستدعى حين ينجح عنصر سلّمي. يعيد (الحالة الجديدة، ملاحظة). الفشل التقني تعالجه إعادة المحاولة في steward."""
    st = json.loads(json.dumps(st)); lv = item['ladder']['level']; sta = item['ladder']['station']
    if lv != st['level']: return st, 'عنصر من مستوى قديم'
    if sta == 'data':
        st['data_done'] = st.get('data_done', 0) + 1
        if st['data_done'] >= spec.get('data_runs_per_level', 2): st['station'] = 'prep'; st['data_done'] = 0
        return st, 'جرعة بيانات للمستوى %d (%d)' % (lv, st['data_done'])
    if sta == 'prep':
        st['station'] = 'train'; return st, 'اكتمل تجهيز بيانات المستوى %d' % lv
    if sta == 'train':
        st['station'] = 'eval'; return st, 'انتهى تدريب المستوى %d؛ إلى التقييم' % lv
    cur = [x for x in spec['levels'] if x['id'] == lv]
    if cur and cur[0].get('eval_sft') and not any(k.startswith('sft_') for k in st['thresholds']):
        st['thresholds'] = dict(st['thresholds'], **cur[0]['eval_sft'])   # عتبات الضبط من تعريف المستوى المثبَّت قبل التشغيل، فلا بوابة فارغة
    ok, why = judge(st['thresholds'], metrics)
    prev = [h for h in st['history'] if h['level'] == lv]
    same = bool(metrics) and bool(prev) and prev[-1]['metrics'] == metrics   # مقاييس متطابقة بالحرف: الأوزان لم تتغير، فالتدريب بلا أثر
    st['history'].append({'level': lv, 'ok': ok, 'metrics': metrics, 'thresholds': st['thresholds'], 'why': why, 't': t})
    if ok:
        st.pop('stuck', None); st['best'] = metrics; st['last_repo'] = repo_of(spec, lv); st['level'] = lv + 1; st['station'] = 'prep'; st['data_done'] = 0; st['attempts'] = {}
        nl, _ = open_level(spec, st)
        base = metrics
        if cur and cur[0].get('eval_sft'):   # خسارة مستوى الضبط على بيانات الضبط لا تُقارَن بخسارة التدريب العام: الأساس آخر مستوى ناجح سابق بخسارة عامة (كان م٩ يُحكم عليه بحدّ ١٫٧٤ من م٣ فيفشل بـ٣٫٣٠ وهو أفضل من م٢ بـ٣٫٥٤٥)
            pre = [h['metrics'] for h in st['history'] if h['ok'] and h['level'] < lv and 'val_loss' in h['metrics'] and not any(k.startswith('sft_') for k in h['metrics'])]
            base = dict(pre[-1]) if pre else {}
        st['thresholds'] = register_thresholds(spec, base, nl)
        return st, 'نجح المستوى %d؛ ارتقاء إلى %d بعتبات %s' % (lv, lv + 1, json.dumps(st['thresholds'], ensure_ascii=False))
    n = st['attempts'].get(str(lv), 0) + 1; st['station'] = 'train'
    if same: n = max(n, MAX_ATTEMPTS); why = list(why) + ['مقاييس مطابقة للمحاولة السابقة بالحرف: التدريب بلا أثر']
    st['attempts'][str(lv)] = n
    if n >= MAX_ATTEMPTS:
        st['features'] = st['features']; st['stuck'] = {'level': lv, 'why': why}
        return st, 'تعثّر المستوى %d بعد %d محاولات: %s (للتدخل)' % (lv, n, '؛ '.join(why))
    return st, 'لم يجتز المستوى %d (%s)؛ تدريب إضافي (محاولة %d)' % (lv, '؛ '.join(why), n + 1)
