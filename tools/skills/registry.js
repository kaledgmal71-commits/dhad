// سجل مهارات نواة: يجمع المحركات المسجَّلة في نواة_عقد ويقابلها ببيان المهارات (manifest.json)، ويحسب الجاهزية بتشغيل اختبارات كل مهارة.
const fs = require('fs'), path = require('path'), cp = require('child_process');
const ROOT = path.join(__dirname, '..', '..');
const R = require(path.join(ROOT, 'site', 'run.js'));
const MANIFEST = path.join(__dirname, 'manifest.json');
const REGS = [['استيعاب', 'سجّل_المحرك'], ['اقتباس', 'سجّل_المحرك'], ['تطور', 'سجّل_المحرك'], ['مجزئ', 'سجّل_المحرك'], ['وحدة_ضاد', 'سجّل']];
function manifest() { return JSON.parse(fs.readFileSync(MANIFEST, 'utf8')).مهارات; }
function registered() {
  let code = 'متغير ع = استورد("ضاد/نواة_عقد")\nمتغير ن = استورد("ضاد/نواة_منسق")\nن.جهّز()\n';
  REGS.forEach(([m, f], i) => { code += 'متغير م' + i + ' = استورد("ضاد/نواة_' + m + '")\nم' + i + '.' + f + '()\n'; });
  code += 'من_أجل (ك في ع.المحركات()) { متغير ص = ع.وصف_المحرك(ك)\nاطبع(ك + "|" + ص["وصف"] + "|" + اربط(رتب(مفاتيح(ص["مدخلات"]))، ",") + "|" + اربط(رتب(مفاتيح(ص["مخرجات"]))، ","))}';
  const r = R.run(code, {});
  if (!r.ok) throw new Error('تعذّر تسجيل المحركات: ' + r.error);
  return r.out.map(l => { const [id, وصف, مدخلات, مخرجات] = l.split('|'); return { id, وصف, مدخلات: مدخلات ? مدخلات.split(',') : [], مخرجات: مخرجات ? مخرجات.split(',') : [] }; });
}
// جاهزية مهارة = كل اختباراتها تنجح (رمز الخروج صفر ولا «فشل N» غير صفرية)
function runTests(files) {
  return files.map(f => {
    const t0 = Date.now(), r = cp.spawnSync(process.execPath, [path.join(ROOT, f)], { cwd: ROOT, encoding: 'utf8', timeout: 240000 });
    const out = (r.stdout || '') + (r.stderr || ''), bad = /فشل\s*[1-9٠-٩]/.test(out) || /FAIL/.test(out);
    return { ملف: f, نجح: r.status === 0 && !bad, ثوانٍ: +(((Date.now() - t0) / 1000).toFixed(1)) };
  });
}
function status(opts) {
  const reg = registered(), man = manifest(), byId = {}; man.forEach(m => { byId[m.id] = m; });
  const items = reg.map(e => {
    const m = byId[e.id]; if (!m) return Object.assign({ حالة: 'غير_مبيَّنة' }, e);
    const res = opts && opts.run ? runTests(m.اختبارات) : null;
    return Object.assign({}, e, { مجال: m.مجال, إصدار: m.إصدار, صلاحيات: m.صلاحيات, حدود: m.حدود, اختبارات: res || m.اختبارات, حالة: res ? (res.every(x => x.نجح) ? 'جاهزة' : 'فاشلة') : 'غير_مشغّلة', قبول_علمي: m.قبول_علمي });
  });
  const orphan = man.filter(m => !reg.some(e => e.id === m.id)).map(m => m.id);
  return { مسجَّل: reg.length, مهارات: items, بيان_بلا_محرك: orphan };
}
module.exports = { manifest, registered, status, runTests };
if (require.main === module) {
  const s = status({ run: process.argv.includes('--run') });
  fs.writeFileSync(path.join(__dirname, 'status.json'), JSON.stringify(s, null, 1));
  console.log(s.مسجَّل, 'محركًا؛', s.مهارات.map(x => x.id + ':' + x.حالة).join(' '), '| بلا محرك:', s.بيان_بلا_محرك.join(',') || '—');
}
