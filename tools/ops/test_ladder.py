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
# ٣ب) بعد الارتقاء تبدأ محطة البيانات (ingest-par.yml) ثم التدريب
j = L.next_job(S, st); check(j['id'] == 'L2-data-1' and j['workflow'] == 'ingest-par.yml' and st['station'] == 'data', 'محطة البيانات أولًا')
st, _ = L.on_done(S, st, j, {}, 't'); j = L.next_job(S, st); check(j['id'] == 'L2-data-2', 'جرعة ثانية')
st, _ = L.on_done(S, st, j, {}, 't'); check(st['station'] == 'prep', 'بعد الجرعات إلى التجهيز')
j = L.next_job(S, st); check(j['id'] == 'L2-prep' and j['workflow'] == 'prepare.yml', 'محطة التجهيز')
st, _ = L.on_done(S, st, j, {}, 't'); check(st['station'] == 'train', 'بعد التجهيز إلى التدريب')
# ٤) المستوى ٢ مفتوح (لا ميزات مطلوبة)؛ وتدريبه يبدأ من أوزان م١
j = L.next_job(S, st); check(j['id'] == 'L2-train' and j['inputs']['init_repo'] == 'kaledgmal/nawa-L1', 'م٢ يبدأ من م١')
# ٥) فشل البوابة: لا ارتقاء، محاولة إضافية
st, _ = L.on_done(S, st, j, {}, 't'); je = L.next_job(S, st)
st, n = L.on_done(S, st, je, {'val_loss': 1.99, 'pair_acc_Q': 0.97, 'pair_acc_H': 0.98}, 't'); check(st['level'] == 2 and st['station'] == 'train' and st['attempts']['2'] == 1 and not st['history'][-1]['ok'], 'فشل بوابة')
# ٦) مقياس غائب = فشل
ok, why = L.judge({'val_loss_max': 1.0}, {}); check(not ok and why, 'غياب القياس فشل')
# ٧) مستوى يتوقف على ميزة غير مبنيّة يُتخطّى؛ ويُفتح حين تُضاف
st2 = NS(); st2['level'] = 3; j = L.next_job(S, st2); check(j['id'] == 'L9-data-1' and st2['level'] == 9 and st2['station'] == 'data', 'تخطي المحجوب يبدأ ببياناته')
_, bl = L.open_level(S, {'level': 3, 'features': []}); check(bl[0]['needs'] == ['sft_mode'], 'المحجوب مدوَّن')
st3 = NS(); st3['level'] = 3; st3['features'] = ['sft_mode']; check(L.next_job(S, st3)['id'] == 'L3-train', 'فتح بالميزة')
# ٨) تعثّر بعد ٣ محاولات يُدوَّن للتدخل
st = NS(); st['thresholds'] = {'val_loss_max': 1.0}
for i in range(3):
    st['station'] = 'eval'; st, n = L.on_done(S, st, {'ladder': {'level': 1, 'station': 'eval'}}, {'val_loss': 2.0}, 't')
check('stuck' in st and 'للتدخل' in n, 'تعثّر للتدخل')
# ٩) استخراج المقاييس
meta = json.dumps({'val_loss': 2.25}); log = 'x\nنتيجة التجربة ٥ ' + json.dumps({'grounded_pair': {'Q_pair': {'n': 200, 'acc': 1.0}, 'H_pair': {'n': 200, 'acc': 0.97}}}, ensure_ascii=False) + '\n'
check(L.parse_metrics(meta, log) == {'val_loss': 2.25, 'pair_acc_Q': 1.0, 'pair_acc_H': 0.97}, 'استخراج المقاييس')
check(L.parse_metrics('x', '') == {}, 'مدخل تالف')
# ١٠) لا يُغيَّر المدخل
st = NS(); snap = json.dumps(st); L.on_done(S, st, {'ladder': {'level': 1, 'station': 'train'}}, {}, 't'); check(json.dumps(st) == snap, 'المدخل لم يُغيَّر')
# المستوى ٩ قابل للمقارنة: تُسجَّل عتبة الخسارة
st = NS(); st['level'] = 8; st['features'] = []; st['station'] = 'eval'; st['thresholds'] = {}
st, n = L.on_done(S, st, {'ladder': {'level': 8, 'station': 'eval'}}, {'val_loss': 2.0, 'pair_acc_Q': 1.0}, 't'); check(st['level'] == 9 and st['thresholds'].get('val_loss_max') == 1.98, 'عتبة الخسارة حين تُقارَن')
# المستوى المتخطَّى لا يُستعمل مستودعه: م٩ بعد نجاح م٢ يبدأ من أوزان م٢
st = NS(); st['level'] = 2; st['station'] = 'eval'; st, _ = L.on_done(S, st, {'ladder': {'level': 2, 'station': 'eval'}}, {'pair_acc_Q': 1.0}, 't')
L.next_job(S, st); st['station'] = 'train'; j = L.next_job(S, st); check(j['id'] == 'L9-train' and j['inputs']['init_repo'] == 'kaledgmal/nawa-L2', 'بداية من آخر مستوى ناجح')
print('نجح' if not fail else 'فشل %d' % len(fail)); sys.exit(1 if fail else 0)
