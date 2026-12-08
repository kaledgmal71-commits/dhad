// واجهة موحَّدة للتحليل الصرفي على الحروف الذرية: فعل (إسناد + لواصق)، اسم (أوزان + لواصق)، جامد (حروف وضمائر وإشارة…).
// تُستعمل في صفحة نواة: طلب «ما جذر كلمة …» و«حلّل صرفيًّا …» يُجاب محليًّا من هذه الطبقة.
'use strict';
const V = require('./morph_clitic.js'), N = require('./morph_noun_clitic.js'), P = require('./morph_particles.js'), PC = require('./morph_particles_clitic.js');
const HAR = /[ً-ْٰ]/;
const norm = s => s.replace(/[ً-ْٰـ]/g, '').replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه');
const AR = /[ء-ي]/;
// توحيد الإملاء المشكول قبل التحليل (الترتيب القانوني للعلامات): الشدة قبل الحركة، تنوين الفتح قبل الألف، نزع سكون ألف الجماعة،
// الألف الخنجرية وألف الوصل، وتمطيط الكشيدة. لا يغيّر المعنى؛ يوحّد الصور الإملائية المختلفة لكلمة واحدة.
const MK = '[ً-ْٰ]';
function canon(w) {
  w = String(w).replace(/ـ/g, '').replace(/ٱ/g, 'ا').replace(/([ى])ٰ/g, '$1').replace(/ٰ/g, 'ا');
  w = w.replace(/\u0651([\u064b-\u0650])/g, '$1\u0651');            // الحركة ثم الشدة (ترتيب المحرك)
  w = w.replace(/\u0644\u0627([\u064b-\u0650]?\u0651[\u064b-\u0650]?)/g, (m, k) => '\u0644' + (k.replace(/\u0651/, '') + '\u0651') + '\u0627');   // لاّ ← لَّا
  w = w.replace(/(ا)(ً)/g, '$2$1').replace(/(\u064e)(\u064b)/g, '$2');   // اً ← ًا ، وفتحة مزدوجة ← تنوين
  w = w.replace(/([وي]ا)\u0652/g, '$1').replace(/(ا)\u0652(?![ء-ي])/g, '$1');
  return w;
}
function analyzeWord(w0) {
  const w = canon(w0);
  const out = [], seen = new Set();
  const push = (a) => { const k = JSON.stringify([a.kind, a.root, a.pattern, a.type, a.pre, a.enc, a.info]); if (!seen.has(k)) { seen.add(k); out.push(a); } };
  const parts = [...P.analyze(w), ...PC.analyze(w)];
  for (const a of parts) push({ kind: 'جامد', type: a.نوع, base: a.جامد || a.شكل, pre: a.سابقة || '', enc: a.ضمير || '', exact: a.ثقة === 'تام', score: a.ثقة === 'تام' ? 0 : 1 });
  const hasVowel = HAR.test(w);
  for (const a of V.analyze(w)) push({ kind: 'فعل', root: a.جذر, pattern: a.وزن, type: a.نوع, bab: a.باب, who: a.ضمير, mood: a.حالة && a.حالة !== 'رفع/ماضٍ' ? a.حالة : '', pre: (a.سوابق || []).join(''), enc: a.لاحقة_مفعول || '', weak: a.معتل, score: 2 + (a.معتل ? 1 : 0) + ((a.سوابق || []).length + (a.لاحقة_مفعول ? 1 : 0)) * 0.5 });
  for (const a of N.analyze(w)) push({ kind: 'اسم', root: a.جذر, pattern: a.وزن, type: a.نوع, bab: a.باب, pre: (a.سوابق || []).join(''), al: !!a.تعريف, enc: a.لاحقة_إضافة || '', weak: a.معتل, score: 2.2 + (a.معتل ? 1 : 0) + ((a.سوابق || []).length + (a.لاحقة_إضافة ? 1 : 0) + (a.تعريف ? 1 : 0)) * 0.3 });
  out.sort((x, y) => x.score - y.score);
  return out;
}
const SKIP = new Set(['ما', 'هو', 'هي', 'جذر', 'وزن', 'اصل', 'كلمه', 'لفظ', 'لفظه', 'حلل', 'حللي', 'تحليل', 'صرفيا', 'صرفي', 'صرف', 'تصريف', 'الكلمه', 'اللفظه', 'هذه', 'هذا', 'لي', 'من', 'فضلك', 'لو', 'سمحت', 'طيب', 'اريد', 'ان', 'احلل', 'التاليه', 'الاتيه', 'التالي', 'الاتي', 'ماهو', 'ماهي', 'بيان', 'اذكر', 'عين', 'استخرج', 'لكلمه', 'للكلمه', 'اعطني', 'اخبرني', 'قل', 'التحليل', 'الصرفي', 'الصرف', 'صرفي', 'الجذر', 'الوزن', 'جذرها', 'وزنها']);
const NOTFILE = new Set(['ملف', 'الملف', 'النص', 'نص', 'كود', 'الكود', 'شيفره', 'الشيفره', 'البرنامج', 'برنامج', 'المرفق', 'ملفي', 'ملفات', 'الملفات']);
// يعيد قائمة الكلمات المطلوب تحليلها إن كان الطلب طلب تحليل صرفي، وإلا null
function parseRequest(text) {
  const t = String(text).trim(); if (!t) return null;
  const n = norm(t);
  const askRoot = /(^|\s)(جذر|وزن|اصل)\s+(الكلمه|كلمه|لفظه|لفظ)?/.test(n) || /(^|\s)ما\s+(هو\s+)?(جذر|وزن)/.test(n);
  const askAnalyze = /(^|\s)(حلل|حللي|تحليل|احلل|استخرج)(\s|$)/.test(n) && /(صرفي|صرف|كلمه|لفظه)/.test(n);
  const askSarf = /صرفيا|تحليل صرفي|التحليل الصرفي/.test(n);
  if (!(askRoot || askAnalyze || askSarf)) return null;
  const q = t.match(/[«"“]([^»"”]+)[»"”]/);
  let words;
  if (q) words = q[1].split(/[^ء-يً-ْٰٱ]+/).filter(Boolean);
  else {
    const toks = t.split(/[^ء-يً-ْٰٱ]+/).filter(Boolean);
    let i = 0; while (i < toks.length && (SKIP.has(norm(toks[i])) || (!HAR.test(toks[i]) && SKIP.has(norm(toks[i]))))) i++;
    words = toks.slice(i);
  }
  words = words.filter(w => AR.test(w));
  if (!words.length || words.length > 12) return null;
  if (words.length === 1 && NOTFILE.has(norm(words[0]))) return null;
  if (words.some(w => NOTFILE.has(norm(w)))) return null;
  // «حلّل هذه الجملة …» بلا قرينة صرفية صريحة لا تُعدّ طلب صرف
  if (!askRoot && !askSarf && !/كلمه|لفظه/.test(n) && words.length > 1) return null;
  return words;
}
// حقول التحليل: أزواج [اسم الحقل، قيمته] تُعرض كما هي؛ لا جمل
const fields = a => {
  if (a.kind === 'جامد') {
    const f = [['النوع', a.type]]; if (a.base) f.push(['الأصل', a.base]); if (a.pre) f.push(['سابقة', a.pre]); if (a.enc) f.push(['الضمير المتصل', a.enc]); return f;
  }
  const f = [['الباب', a.kind === 'فعل' ? 'فعل' : 'اسم'], ['الجذر', a.root.split('').join(' ')], ['الوزن', a.pattern + ' (' + a.type + (a.bab ? '، ' + a.bab : '') + ')']];
  if (a.who) f.push(['الإسناد', a.who]); if (a.mood) f.push(['الحالة', a.mood]);
  if (a.pre) f.push(['السوابق', a.pre]); if (a.al) f.push(['التعريف', 'ال']); if (a.enc) f.push([a.kind === 'فعل' ? 'ضمير المفعول' : 'ضمير الإضافة', a.enc]);
  return f;
};
// تحليل الطلب: [{كلمة، تحليلات:[{حقول}]}] أو null إن لم يكن طلب صرف؛ كلمة بلا تحليل تحمل قائمة فارغة
function analyze(text) {
  const words = parseRequest(text); if (!words) return null;
  return words.map(w => ({ 'كلمة': w, 'مشكولة': HAR.test(w), 'تحليلات': analyzeWord(w).slice(0, 4).map(a => ({ 'حقول': fields(a) })) }));
}
module.exports = { canon, analyzeWord, parseRequest, analyze, fields };
