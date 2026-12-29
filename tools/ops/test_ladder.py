import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ladder as L
fail = []
def NS():
    s = L.new_state(); s['station'] = 'train'; return s   # اختبارات المحطات اللاحقة تبدأ من التدريب
def check(c, m):
    if not c: fail.append(m); print('✗', m)
S = L.load(); st = NS()
# ١) المستوى ١ مفتوح، مهمة تدريب بمستودعه الخاص
j = L.next_job(S, st); check(j and j['id'] == 'L1-train' and j['inputs']['hf_repo'] == 'kaledgmal/nawa-L1' and j['ladder']['station'] == 'train', 'تدريب م١')
# ٢) نجاح التدريب ← تقييم
st, n = L.on_done(S, st, j, {}, 't'); j = L.next_job(S, st); check(st['station'] == 'eval' and j['id'] == 'L1-eval' and j['inputs']['init_repo'] == 'kaledgmal/nawa-L1' and 'e5_nb1' in j['inputs']['lab'], 'تقييم م١')
# ٣) بلا عتبات مسجَّلة (الأساس): ينجح ويسجّل عتبات م٢ من مقاييسه
m1 = {'val_loss': 2.0, 'pair_acc_Q': 0.99, 'pair_acc_H': 0.98}
st, n = L.on_done(S, st, j, m1, 't'); check(st['level'] == 2 and st['thresholds'] == {'pair_acc_Q_min': 0.98, 'pair_acc_H_min': 0.97}, 'ارتقاء وتسجيل عتبات')
# ٣ب) بعد الارتقاء يبدأ المستوى بالتجهيز مباشرة (لا استيعاب)، ثم التدريب
j = L.next_job(S, st); check(j['id'] == 'L2-prep' and j['workflow'] == 'prepare.yml' and st['station'] == 'prep', 'المستوى يبدأ بالتجهيز')
st, _ = L.on_done(S, st, j, {}, 't'); check(st['station'] == 'train', 'بعد التجهيز إلى التدريب')
# ٤) المستوى ٢ مفتوح (لا ميزات مطلوبة)؛ وتدريبه يبدأ من أوزان م١
j = L.next_job(S, st); check(j['id'] == 'L2-train' and j['inputs']['init_repo'] == 'kaledgmal/nawa-L1', 'م٢ يبدأ من م١')
# ٥) فشل البوابة: لا ارتقاء، محاولة إضافية
st, _ = L.on_done(S, st, j, {}, 't'); je = L.next_job(S, st)
st, n = L.on_done(S, st, je, {'val_loss': 1.99, 'pair_acc_Q': 0.97, 'pair_acc_H': 0.98}, 't'); check(st['level'] == 2 and st['station'] == 'train' and st['attempts']['2'] == 1 and not st['history'][-1]['ok'], 'فشل بوابة')
# ٦) مقياس غائب = فشل
ok, why = L.judge({'val_loss_max': 1.0}, {}); check(not ok and why, 'غياب القياس فشل')
# ٧) مستوى يتوقف على ميزة غير مبنيّة يُتخطّى؛ ويُفتح حين تُضاف
st2 = NS(); st2['level'] = 3; j = L.next_job(S, st2); check(j['id'] == 'L9-prep' and st2['level'] == 9 and st2['station'] == 'prep', 'تخطي المحجوب يبدأ بتجهيزه')
_, bl = L.open_level(S, {'level': 3, 'features': []}); check(bl[0]['needs'] == ['sft_mode'], 'المحجوب مدوَّن')
st3 = NS(); st3['level'] = 3; st3['features'] = ['sft_mode']; check(L.next_job(S, st3)['id'] == 'L3-train', 'فتح بالميزة')
# ٨) تعثّر بعد ٣ محاولات يُدوَّن للتدخل
st = NS(); st['thresholds'] = {'val_loss_max': 1.0}
for i in range(3):
    st['station'] = 'eval'; st, n = L.on_done(S, st, {'ladder': {'level': 1, 'station': 'eval'}}, {'val_loss': 2.0}, 't')
check('stuck' in st and 'للتدخل' in n, 'تعثّر للتدخل')
# ٨ب) مقاييس مطابقة بالحرف لمحاولة سابقة = تدريب بلا أثر: تعثّر فوري، ومستوى متعثّر لا يُعاد إطلاقه حتى تُزال العلامة
st = NS(); st['thresholds'] = {'val_loss_max': 1.0}; ev = {'ladder': {'level': 1, 'station': 'eval'}}
st['station'] = 'eval'; st, n = L.on_done(S, st, ev, {'val_loss': 2.0}, 't'); check('stuck' not in st, 'أول فشل لا يتعثّر')
st['station'] = 'eval'; st, n = L.on_done(S, st, ev, {'val_loss': 2.0}, 't'); check('stuck' in st and 'بلا أثر' in n.replace('التدريب بلا أثر', 'بلا أثر') and st['attempts']['1'] >= 3, 'مقاييس مطابقة: تعثّر فوري')
check(L.next_job(S, st) is None, 'المستوى المتعثّر لا يُعاد إطلاقه')
st.pop('stuck'); check(L.next_job(S, st) is not None, 'بعد إزالة العلامة يُطلق من جديد')
st = NS(); st['thresholds'] = {'val_loss_max': 1.0}; st['station'] = 'eval'; st, _ = L.on_done(S, st, ev, {'val_loss': 2.0}, 't')
st['station'] = 'eval'; st, _ = L.on_done(S, st, ev, {'val_loss': 1.7}, 't'); check('stuck' not in st, 'مقاييس تتحسن ولو لم تجتز: لا تعثّر مبكر')
# ٩) استخراج المقاييس
meta = json.dumps({'val_loss': 2.25}); log = 'x\nنتيجة التجربة ٥ ' + json.dumps({'grounded_pair': {'Q_pair': {'n': 200, 'acc': 1.0}, 'H_pair': {'n': 200, 'acc': 0.97}}}, ensure_ascii=False) + '\n'
check(L.parse_metrics(meta, log) == {'val_loss': 2.25, 'pair_acc_Q': 1.0, 'pair_acc_H': 0.97}, 'استخراج المقاييس')
check(L.parse_metrics('x', '') == {}, 'مدخل تالف')
check(L.parse_metrics('{"val_loss": NaN}', '') == {}, 'val_loss=NaN لا يُقبل مقياسًا')
check(L.judge({'val_loss_max': 3.0}, {'val_loss': float('nan')})[0] is False, 'بوّابة لا تجيز NaN')
check(L.judge({'val_loss_max': 3.0}, {'val_loss': float('inf')})[0] is False, 'بوّابة لا تجيز inf')
# ١٠) لا يُغيَّر المدخل
st = NS(); snap = json.dumps(st); L.on_done(S, st, {'ladder': {'level': 1, 'station': 'train'}}, {}, 't'); check(json.dumps(st) == snap, 'المدخل لم يُغيَّر')
# المستوى ٩ قابل للمقارنة: تُسجَّل عتبة الخسارة
st = NS(); st['level'] = 8; st['features'] = []; st['station'] = 'eval'; st['thresholds'] = {}
st, n = L.on_done(S, st, {'ladder': {'level': 8, 'station': 'eval'}}, {'val_loss': 2.0, 'pair_acc_Q': 1.0}, 't'); check(st['level'] == 9 and st['thresholds'].get('val_loss_max') == 1.98, 'عتبة الخسارة حين تُقارَن')
# المستوى المتخطَّى لا يُستعمل مستودعه: م٩ بعد نجاح م٢ يبدأ من أوزان م٢
st = NS(); st['level'] = 2; st['station'] = 'eval'; st, _ = L.on_done(S, st, {'ladder': {'level': 2, 'station': 'eval'}}, {'pair_acc_Q': 1.0}, 't')
L.next_job(S, st); st['station'] = 'train'; j = L.next_job(S, st); check(j['id'] == 'L9-train' and j['inputs']['init_repo'] == 'kaledgmal/nawa-L2', 'بداية من آخر مستوى ناجح')
# المستوى ٣: تقييم الضبط المسنود على المحجوز (e9)
lv3 = [x for x in S['levels'] if x['id'] == 3][0]
check(L.register_thresholds(S, {'val_loss': 3.0}, lv3) == lv3['eval_sft'] and lv3['eval_sft']['sft_faithful_min'] >= 0.9, 'عتبات الضبط ثابتة من التعريف')
st = NS(); st['level'] = 3; st['station'] = 'eval'; st['features'] = ['sft_mode']; j = L.next_job(S, st)
check(j['id'] == 'L3-eval' and j['inputs']['sft'] == '1' and j['inputs']['lab'].endswith('e10_constrained_eval.py') and j['inputs']['init_repo'] == L.repo_of(S, 3) == 'kaledgmal/nawa-L3r', 'مهمة التقييم تشغّل e10 المقيَّد على أوزان م٣')
l9 = '\u0646\u062a\u064a\u062c\u0629 \u0627\u0644\u062a\u062c\u0631\u0628\u0629 \u0669 ' + json.dumps({'all': {'n': 40, 'faithful': 0.95, 'responded': 0.9, 'source_ok': 0.7, 'abstained': 0.2}})
m9 = L.parse_metrics('x', 'a\n' + l9 + '\n')
check(m9 == {'sft_faithful': 0.95, 'sft_responded': 0.9, 'sft_source_ok': 0.7, 'sft_abstained': 0.2}, 'استخراج مقاييس ٩')
check(L.judge(lv3['eval_sft'], m9)[0] and not L.judge(lv3['eval_sft'], dict(m9, sft_faithful=0.5))[0] and not L.judge(lv3['eval_sft'], {})[0], 'الحكم: ينجح/يفشل/غياب القياس يفشل')
l10 = '\u0646\u062a\u064a\u062c\u0629 \u0627\u0644\u062a\u062c\u0631\u0628\u0629 \u0661\u0660 ' + json.dumps({'locate': {'n': 9, 'key_hit': 0.61}, 'continue': {'n': 9, 'first5': 0.4}, 'all': {'n': 40, 'faithful': 0.97, 'responded': 0.85, 'source_ok': 0.8, 'abstained': 0.2, 'raw_faithful': 0.71}})
m10 = L.parse_metrics('x', 'a\n' + l10 + '\n')
check(m10.get('sft_faithful') == 0.97 and m10.get('sft_raw_faithful') == 0.71 and m10.get('sft_locate_key_hit') == 0.61 and m10.get('sft_continue_first5') == 0.4, 'استخراج مقاييس ١٠ المقيَّدة')
check(L.judge(lv3['eval_sft'], m10)[0] and not L.judge(lv3['eval_sft'], dict(m10, sft_responded=0.5))[0], 'الحكم بالمقيَّد: ينجح بأمانة 0.97 ويفشل لو قلّ الرد')
real = open(__file__.rsplit('/', 1)[0] + '/fixtures/kaggle_e9_line.txt', encoding='utf-8').read()   # سطر حقيقي بصيغة سجل كاجل (JSON مهروب) من تقييم L3r
mr = L.parse_metrics(json.dumps({'val_loss': 0.3232}), real)
check(mr.get('sft_faithful') == 0.7667 and mr.get('sft_responded') == 0.9267, 'مقاييس ٩ من سجل كاجل الخام (كان الحكم يسجّل «غاب sft_faithful» دائمًا)')
check(not L.judge(lv3['eval_sft'], mr)[0] and any('sft_faithful' in w for w in L.judge(lv3['eval_sft'], mr)[1]), 'حكم L3 بالمقاييس الحقيقية: يفشل على الأمانة 0.767')
st = NS(); st['level'] = 3; st['station'] = 'eval'; st['features'] = ['sft_mode']; st['thresholds'] = {}
st2, n = L.on_done(S, st, {'ladder': {'level': 3, 'station': 'eval'}}, {}, 't'); check(st2['level'] == 3 and not st2['history'][-1]['ok'], 'بوابة م٣ لا تمرّ بلا قياس ٩')
# بعد نجاح م٣ (ضبط) تُشتقّ عتبة خسارة م٩ من آخر مستوى بخسارة عامة (م٢) لا من خسارة الضبط
st = NS(); st['level'] = 3; st['station'] = 'eval'; st['features'] = ['sft_mode']; st['thresholds'] = dict(lv3['eval_sft']); st['history'] = [{'level': 2, 'ok': True, 'metrics': {'val_loss': 3.545}}]
st2, n = L.on_done(S, st, {'ladder': {'level': 3, 'station': 'eval'}}, dict(m10, val_loss=1.76), 't')
check(st2['thresholds'].get('val_loss_max') == round(3.545 * 0.99, 4), 'عتبة م٩ من خسارة م٢ العامة لا من خسارة الضبط: %s' % st2.get('thresholds'))
S3 = json.loads(json.dumps(S)); [l.update(repo='kaledgmal/nawa-X') for l in S3['levels'] if l['id'] == 3]
check(L.repo_of(S3, 3) == 'kaledgmal/nawa-X' and L.repo_of(S3, 2) == S['repo_prefix'] + '2', 'مفتاح repo في المستوى يتقدّم على البادئة ولا يمسّ غيره')
print('نجح' if not fail else 'فشل %d' % len(fail)); sys.exit(1 if fail else 0)
