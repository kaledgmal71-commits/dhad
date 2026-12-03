// لا إجابات مقولبة في بنية نواة: لا نص جاهز يُنسب إلى نواة في المحركات ولا في الواجهة.
// المحركات تُرجع بيانات وحالات (رموز)؛ الكلام يُولَّد. يفحص هذا الاختبار: (١) المصدر: لا عبارات ردّ بصيغة المتكلم ولا رسائل فشل نصية،
// (٢) السلوك: طلبات اجتماعية وهوية وقدرات وخارج النطاق وإحالة تُعيد ردًّا فارغًا من المحرك.
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..');
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };

// ١) المصدر
const BAN = [
  'لم أجد', 'لا أرى', 'لا أملك', 'لا أستطيع', 'لا أكتب', 'أستطيع', 'يمكنني', 'أنا نواة', 'جهّزتُ', 'جمعتُ', 'أصلحتُ', 'أعدتُ',
  'توقفت هنا', 'لم أنفّذ', 'لم يتوفر بعد', 'تعذّر التوليد', 'تعذّر إتمام', 'أعد المحاولة', 'وعليكم السلام', 'أهلًا بك', 'عفوًا.',
  'في أمان الله', 'في أتم الجاهزية', 'اكتب ما تريد', 'بأي لغة', 'ضع الاقتباس', 'ضع النص', 'لا ملفات عندي', 'خارج ما أقوم به',
  'ألصق النص بعد', 'أخبرني أي', 'كان ردّي السابق', 'التشكيل غير متاح', 'لا أفحص', 'سمِّ اللغة',
  'أحتاج نصين', 'أي كلمة أحلّل', 'لم أستخرج', 'حوّلتُها', 'بدّلتُها', 'حذفتُها', 'أغلقتُها', 'لم أطبّقه', 'لم أتعرف', 'عيّنتُ', 'هيّأتُ', 'قبل أن أشرحها', 'أقابلهما', 'أعطني مقطعًا', 'أحتاج ثلاث جمل', 'أبحث فيه وحده', 'لا فروق بين النسختين.', 'ما أصلحته', 'الشيفرة بعد الإصلاح', 'نتيجة التشغيل:', 'مثال شُغِّل الآن', 'هذا البرنامج، وقد شُغِّل الآن', 'نصوص حرفية من الكتب كما وردت'
];
const files = [];
const walk = (d, f) => fs.readdirSync(d).forEach(n => { const p = path.join(d, n); if (fs.statSync(p).isDirectory()) walk(p, f); else f(p); });
fs.readdirSync(path.join(root, 'stdlib')).filter(n => /^نواة_.*\.dhad$/.test(n)).forEach(n => files.push(path.join(root, 'stdlib', n)));
['nawa.js', 'nawa.fiqh.js', 'nawa.retrieve.js', 'nawa.morph.js', 'nawa.dia.js', 'nawa.worker.js', 'nawa.app.js', 'nawa.files.js'].forEach(n => { const p = path.join(root, 'site', 'assets', n); if (fs.existsSync(p)) files.push(p); });
// استثناءات مبررة بالسطر (تعليمات للنموذج المولِّد لا ردود للمستخدم): تُعلَّم بـ «@instruction»
for (const f of files) {
  const src = fs.readFileSync(f, 'utf8').split('\n');
  src.forEach((ln, i) => {
    if (/^\s*(#|\/\/)/.test(ln) || ln.includes('@instruction')) return;
    for (const b of BAN) if (ln.includes(b)) ok(false, path.basename(f) + ':' + (i + 1) + ' يحوي عبارة ردّ جاهز «' + b + '»');
  });
}
// بنية: لا ردّ نصي مركَّب في أي محرك (الردّ فارغ دائمًا) ولا دوال صياغة نصية
for (const f of files.filter(x => x.endsWith('.dhad'))) {
  const src = fs.readFileSync(f, 'utf8');
  const b = path.basename(f);
  if (/"رد": [^"\s]/.test(src.replace(/"رد": نص\b/g, ''))) ok(false, b + ' يركّب ردًّا نصيًّا');
  if (/صدّر دالة صغ\(/.test(src)) ok(false, b + ' فيه دالة صياغة نصية');
  if (/دالة _أضف_البادئة|"بادئة": بادئة/.test(src)) ok(false, b + ' فيه بادئة ردّ');
}
ok(true, 'scan');

// ٢) السلوك
const R = require(path.join(root, 'site', 'run.js'));
const pre = 'متغير س = استورد("ضاد/نواة_منسق")\nمتغير ح = استورد("ضاد/نواة_حوار")\n';
const run = (q) => { const r = R.run(pre + 'متغير ب = س.نفّذ_الطلب(' + JSON.stringify(q) + '،{})\nاطبع(ب["نوع"]،ب["رد"]=="")', { maxMs: 120000, maxSteps: 3e9 }); return r.ok ? r.out[0] : 'ERR ' + JSON.stringify(r).slice(0, 120); };
for (const q of ['السلام عليكم', 'مرحبا', 'كيف حالك', 'من أنت', 'ما هي قدراتك', 'شكرا', 'مع السلامة', 'الطقس جميل اليوم', 'اشرح ما قلت']) {
  const o = run(q); ok(/ صحيح$/.test(o), 'رد المحرك فارغ لـ«' + q + '»: ' + o);
}
const keys = R.run(pre + 'اطبع(يحوي(مفاتيح(ح)،"ردّ")،يحوي(مفاتيح(ح)،"بادئة"))', { maxMs: 60000, maxSteps: 1e9 });
ok(keys.ok && keys.out[0] === 'خطأ خطأ', 'وحدة الحوار بلا دوال ردّ');
console.log('nawa-no-canned: pass', pass, 'fail', fail);
process.exit(fail ? 1 : 0);
