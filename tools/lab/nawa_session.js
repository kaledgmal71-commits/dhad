// جلسة نواة بلا متصفح: تحمّل محرك ضاد المبني (dist/assets/engine.api.js) وتُهيّئ الجلسة بقاعدة الموقع كما يفعل العامل (site/assets/nawa.worker.js)،
// فتُجاب مئات الأسئلة في ثوانٍ لقياس المنسّق وحده (بلا البحث في المكتبة ولا طبقات الصفحة). الاستعمال: const {open} = require('./nawa_session'); const s = open(); s.ask('...').
const fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..', '..');
function conv(v) {
  if (v === null || v === undefined) return null;
  if (Object.prototype.toString.call(v) === '[object Map]') { const o = {}; v.forEach((x, k) => { o[k] = conv(x); }); return o; }
  if (Array.isArray(v)) return v.map(conv);
  if (typeof v === 'object' && v.constructor && v.constructor.name === 'Set') return Array.from(v).map(conv);
  if (typeof v === 'function') return null;
  return v;
}
function open(dist) {
  dist = dist || path.join(ROOT, 'dist');
  const box = {}; new Function(fs.readFileSync(path.join(dist, 'assets', 'engine.api.js'), 'utf8')).call(box);
  const api = box.__api;
  const c = api.compile(api.parse('استورد("ضاد/نواة_جلسة")'));
  const vm = new api.VM({ maxSteps: 1e9, maxMs: 60000, onPrint() {}, onSaveFile() {} });
  vm.run(c.mainChunkIndex, c.functionChunks);
  const LIM = { 'تهيئة': { maxSteps: 4e9, maxMs: 180000 }, 'اسأل': { maxSteps: 3e9, maxMs: 60000 } };
  const call = (a, x, y) => conv(vm.callHost([a, x === undefined ? null : x, y === undefined ? null : y], LIM[a] || { maxSteps: 4e9, maxMs: 600000 }));
  call('تهيئة', fs.readFileSync(path.join(dist, 'nawa', 'base.json'), 'utf8'));
  try { call('دليل', fs.readFileSync(path.join(dist, 'nawa', 'guide.json'), 'utf8')); } catch (e) { /* الدليل اختياري */ }
  return { call, ask: (t) => call('اسأل', t), reset: () => call('صفّر_السياق') };
}
module.exports = { open };
