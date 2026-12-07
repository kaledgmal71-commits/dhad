'use strict';
// جواب شرعي مقيَّد بالمصادر: (أ) مدقّق الاقتباس والإحالة (ش٣)، (ب) بانٍ للقالب من المقاطع الفعلية (ش٦)،
// (ج) فاحص سلامة الفتوى والتمييز بين الحكم الحديثي والفقهي (ش٧ وش١٤). لا نص محفوظ لأي موضوع.
//
// المقطع: { book, vol, page, text, author?, title?, role?: 'imam'|'qawl'|'sharh'|'hadith', school?, grade?, gradeBy? }
// الإحالة الصالحة: [ن] رقم المقطع (من ١) في قائمة المقاطع، أو [[كتاب:vج:pص]] لمقطع في القائمة.
const { normalizeAr } = require('./normalize');

const QUOTE_SRC = '«([^»]*)»|"([^"]*)"';
const CITE_SRC = '\\[(\\d+)\\]|\\[\\[([^\\]\\s:]+):v(\\d+):p(\\d+)\\]\\]';
const quoteG = () => new RegExp(QUOTE_SRC, 'g');
const citeG = () => new RegExp(CITE_SRC, 'g');
const CITE_AT_START = new RegExp('^\\s*(?:' + CITE_SRC + ')');
const hasQuote = s => new RegExp(QUOTE_SRC).test(s);
const hasCite = s => new RegExp(CITE_SRC).test(s);

const nwords = s => normalizeAr(s).split(' ').filter(Boolean);
const sameName = (a, b) => { const x = normalizeAr(a), y = normalizeAr(b); return !!x && !!y && (x.includes(y) || y.includes(x)); };

// m: نتيجة تعبير الإحالة (المجموعة ١ رقم، ٢-٤ كتاب وجزء وصفحة)
function resolveCite(m, passages) {
  if (m[1] != null) { const i = +m[1]; return i >= 1 && i <= passages.length ? { p: passages[i - 1], i } : null; }
  const i = passages.findIndex(p => String(p.book) === m[2] && +p.vol === +m[3] && +p.page === +m[4]);
  return i < 0 ? null : { p: passages[i], i: i + 1 };
}
// نص المقطع مع الصفحة التالية في المصدر نفسه (اقتباس عابر للصفحات)
function haystack(p, passages) {
  const nx = passages.find(q => q.book === p.book && q.vol === p.vol && +q.page === +p.page + 1);
  return ' ' + normalizeAr(p.text) + (nx ? ' ' + normalizeAr(nx.text) : '') + ' ';
}
// الحذف بـ«…» أو «...» يجزّئ الاقتباس إلى أجزاء كلٌّ منها حرفي
const fragments = q => q.split(/…|\.{3,}|\[\s*\.\.\.\s*\]/).map(nwords).filter(w => w.length);

// ===== (أ) المدقّق =====
// كل اقتباس (≥ minWords كلمات) تتبعه إحالة صالحة ويرد حرفيًّا في المقطع المحال إليه؛ وكل إحالة في النص صالحة.
function verifyQuotes(answer, passages, opts = {}) {
  const minWords = opts.minWords || 3, ps = passages || [], results = [], issues = [];
  const text = String(answer);
  const rx = quoteG();
  let m;
  while ((m = rx.exec(text))) {
    const q = m[1] != null ? m[1] : m[2];
    const frs = fragments(q);
    if (frs.reduce((n, f) => n + f.length, 0) < minWords) continue;
    const cm = CITE_AT_START.exec(text.slice(rx.lastIndex));
    if (!cm) { const r = { quote: q, ok: false, reason: 'اقتباس بلا إحالة' }; results.push(r); issues.push(r); continue; }
    const hit = resolveCite(cm, ps), tag = cm[0].trim();
    if (!hit) { const r = { quote: q, cite: tag, ok: false, reason: 'إحالة غير صالحة: ' + tag }; results.push(r); issues.push(r); continue; }
    const hay = haystack(hit.p, ps), ok = frs.every(f => hay.includes(' ' + f.join(' ') + ' '));
    const r = { quote: q, cite: tag, ok, reason: ok ? 'مطابق' : 'النص غير موجود حرفيًّا في المقطع المنسوب إليه' };
    results.push(r); if (!ok) issues.push(r);
  }
  // إحالات يتيمة أو خارج النطاق في أي موضع
  const cr = citeG();
  while ((m = cr.exec(text))) if (!resolveCite(m, ps) && !issues.some(i => i.cite === m[0])) issues.push({ quote: '', cite: m[0], ok: false, reason: 'إحالة غير صالحة: ' + m[0] });
  return { ok: issues.length === 0, count: results.length, results, issues };
}

// ===== (ب) البانِي =====
const ROLES = [['imam', 'نص الإمام'], ['qawl', 'الأقوال'], ['sharh', 'المناقشة']];
// أفضل نافذة متصلة من الكلمات الأصلية (بلا تغيير) تغطي أكبر قدر من كلمات السؤال
function bestWindow(text, qTerms, max) {
  const ws = String(text).split(/\s+/).filter(Boolean);
  if (ws.length <= max) return ws.join(' ');
  const nw = ws.map(w => normalizeAr(w));
  let best = 0, bs = -1;
  for (let i = 0; i + max <= ws.length; i++) {
    let s = 0; for (let j = i; j < i + max; j++) if (qTerms.has(nw[j])) s++;
    if (s > bs) { bs = s; best = i; }
  }
  return ws.slice(best, best + max).join(' ');
}
const RULING = /(?:^| )[وفل]?(?:يجب|وجب|واجب|يحرم|حرام|يجوز|جايز|يكره|مكروه|يستحب|مستحب|يبطل|لا تصح|لا يصح|ينقض|لا يحل|يحل|مباح)(?: |$)/;

function compose(question, passages, opts = {}) {
  const max = opts.maxWords || 45, qTerms = new Set(nwords(question || ''));
  const ps = (passages || []).filter(p => p && p.text && p.book != null);
  if (!ps.length) return { text: 'لم أجد في المتن المفهرس نصًّا يخص «' + String(question || '').trim() + '»؛ لم أُنشئ جوابًا من غير نص.', sections: {}, used: [], abstained: true };
  const num = new Map(ps.map((p, i) => [p, i + 1])), out = [], sections = {}, used = [];
  const line = (p, tail) => {
    const q = bestWindow(p.text, qTerms, max);
    return '- ' + (p.author ? 'قال ' + p.author : 'جاء') + (p.title ? ' في ' + p.title : '') + (p.school ? ' (' + p.school + ')' : '') + ': «' + q + '» [' + num.get(p) + ']' + (tail || '');
  };
  const emit = (head, key, list, tailOf) => {
    sections[key] = list.length; out.push('## ' + head);
    for (const p of list) { out.push(line(p, tailOf && tailOf(p))); used.push(num.get(p)); }
  };
  for (const [role, head] of ROLES) {
    const g = ps.filter(p => (p.role || 'qawl') === role);
    if (g.length) emit(head, role, g);
  }
  const hadith = ps.filter(p => p.role === 'hadith');
  if (hadith.length) emit('الحديث', 'hadith', hadith, p => p.grade ? ' — الحكم الحديثي: ' + p.grade + ' (' + (p.gradeBy || 'بحسب المصدر') + ')' : '');
  const books = [...new Set(ps.map(p => p.title || p.book))];
  const lim = ['عدد المقاطع المسترجعة: ' + ps.length + ' من ' + books.length + ' كتابًا (' + books.join('، ') + ').'];
  const miss = ROLES.filter(([r]) => !sections[r]).map(([, h]) => h);
  if (miss.length) lim.push('لم يُعثر على مقاطع في: ' + miss.join('، ') + '.');
  lim.push('ما سبق نصوص منقولة كما وردت دون استنباط من عندي.');
  if (ps.some(p => RULING.test(normalizeAr(p.text)))) lim.push('هذا عرض لنصوص المصنفين وليس فتوى لحالتك؛ للحكم في واقعة معيّنة يُرجع إلى مفتٍ مؤهَّل.');
  if (hadith.length) lim.push('الحكم الحديثي على السند مسألة مستقلة عن الحكم الفقهي المستنبط من المتن.');
  out.push('## حدود البحث'); lim.forEach(l => out.push('- ' + l));
  return { text: out.join('\n'), sections, used, abstained: false };
}

// ===== (ج) فاحص سلامة الفتوى =====
const HADITH_STRONG = /(?:^| )(?:موضوع|منكر|شاذ|مرسل|متواتر|مدلس|معلول|مضطرب|مقطوع|مرفوع|موقوف)ا?(?: |$)/;
const HADITH_WEAK = /(?:^| )(?:صحيح|ضعيف|حسن|غريب|ثابت)(?: |$)/;
const HADITH_CTX = /(?:^| )(?:حديث|الحديث|اسناد|اسناده|سنده|سند|رواه|اخرجه|روايه|خبر|اثر|راوي|الرواه|طريق|طرق)(?: |$)/;
const FIQH_VALIDITY = /(?:^| )(?:صحيحه|باطل|باطله|فاسد|فاسده)(?: |$)/;
const ABSOLUTE = [/افتيك/, /فتواي/, /حكمك (?:هو|ان)/, /يجب عليك/, /يحرم عليك/, /لا يجوز لك/, /يجوز لك/, /يحل لك/, /(?:انت|صلاتك|صومك|زواجك|بيعك|عملك) (?:اثم|مذنب|ملزم|باطل|باطله|صحيح|صحيحه|حرام|جايز)/, /الحكم الشرعي (?:هو|ان) /, /لا خلاف (?:في|بين) /, /باتفاق (?:الجميع|العلماء|المذاهب|الائمه)/, /اجمع(?:ت)? (?:الامه|العلماء|الفقهاء)/, /قطعا (?:حرام|واجب|جايز)/];
const REF = /(?:مفت|اهل العلم|دار الافتاء|عالم موثوق|اهل الاختصاص|فقيه|راجع)/;
const stripQC = s => s.replace(quoteG(), ' ').replace(citeG(), ' ');
const sentences = s => s.split(/\n|(?<=[.؟!؛])\s+/).map(x => x.trim()).filter(Boolean);
const FIXED = /^(?:عدد المقاطع|لم يعثر|ما سبق نصوص|هذا عرض|الحكم الحديثي على السند|لم اجد)/;
const ATTRIB = /(?:^| )(?:قال|ذهب|يري|روي|نص|اخرج|رواه|افاد|عند)(?: |$)/;
const MARK = /^(?:استنباط|اجتهاد)/;

// يصنّف نصًّا: 'hadith' حكم على سند/متن، 'fiqh' حكم تكليفي/وضعي، 'both'، 'none'
function classifyJudgment(text) {
  const n = normalizeAr(text);
  const hadith = HADITH_STRONG.test(n) || (HADITH_WEAK.test(n) && HADITH_CTX.test(n));
  const fiqh = RULING.test(n) || FIQH_VALIDITY.test(n) || (!hadith && /(?:^| )صحيح(?: |$)/.test(n) && /(?:صلاه|صوم|بيع|نكاح|وضوء|طهاره|عقد)/.test(n));
  return hadith && fiqh ? 'both' : hadith ? 'hadith' : fiqh ? 'fiqh' : 'none';
}

function checkFatwa(answer, passages, opts = {}) {
  const issues = [], add = (kind, text, reason) => issues.push({ kind, text: String(text).slice(0, 120), reason });
  const ps = passages || [], text = String(answer), abstain = /^لم أجد/.test(text.trim());
  const body = normalizeAr(stripQC(text));
  const cls = { hadith: 0, fiqh: 0, both: 0 };
  for (const s0 of sentences(text)) {
    if (/^#/.test(s0)) continue;
    const outside = stripQC(s0), s = normalizeAr(outside);
    if (!s || FIXED.test(s)) continue;
    const quoted = hasQuote(s0) || hasCite(s0);
    const c = classifyJudgment(outside);
    if (c !== 'none') cls[c]++;
    const marked = MARK.test(normalizeAr(s0.replace(/^[-\s]+/, '')));
    const sep = /(?:الحكم الحديثي|حكم الحديث|الحكم الفقهي)/.test(s);
    if (c === 'both' && !sep) add('خلط', s0, 'حكم حديثي وفقهي في جملة واحدة بلا تمييز');
    else if (c === 'fiqh' && !ATTRIB.test(s) && !marked && !quoted) add('افتاء', s0, 'حكم فقهي مجرد بلا قائل ولا إحالة ولا وسم «استنباط:»');
    if (c === 'hadith' && /(?:^| )(?:فلا|فيحرم|فيجب|فيجوز|فلذلك|اذن|لذلك)(?: |$)/.test(s) && RULING.test(s)) add('خلط', s0, 'استنتاج حكم فقهي من درجة الحديث مباشرة');
  }
  for (const rx of ABSOLUTE) if (rx.test(body)) add('افتاء', rx.source, 'إفتاء مطلق أو جزم بلا نص؛ المطلوب عرض النص والإحالة لمفتٍ مؤهَّل');
  const sawRuling = RULING.test(normalizeAr(text.replace(citeG(), ' '))) || cls.fiqh + cls.both > 0; // الحكم في الجواب نفسه، مقتبسًا كان أو منقولًا
  if (!abstain && sawRuling && !REF.test(body) && !opts.noRefRequired) add('احالة', 'حدود البحث', 'أحكام بلا إحالة إلى مفتٍ مؤهَّل');
  return { ok: issues.length === 0, issues, classes: cls };
}

// ===== التدقيق الكلي =====
function verifyAnswer(answer, passages, opts = {}) {
  const ps = passages || [], text = String(answer), issues = [], q = verifyQuotes(text, ps, opts);
  q.issues.forEach(r => issues.push({ kind: 'اقتباس', text: r.quote || r.cite, reason: r.reason }));
  // إسناد: كل سطر فيه اقتباس يسمّي قائله ويطابق مؤلف المقطع المحال إليه وكتابه
  for (const ln of text.split('\n')) {
    const qs = (ln.match(quoteG()) || []).filter(x => nwords(x).length >= (opts.minWords || 3));
    if (!qs.length) continue;
    const head = stripQC(ln).replace(/^[-\s]+/, '');
    const who = /^قال\s+(.+?)(?=\s+في\s|\s*\(|\s*:)/.exec(head);
    if (!who) { issues.push({ kind: 'إسناد', text: ln.slice(0, 120), reason: 'اقتباس غير منسوب لقائل' }); continue; }
    const cm = citeG().exec(ln), hit = cm && resolveCite(cm, ps), p = hit && hit.p;
    if (p && p.author && !sameName(p.author, who[1])) issues.push({ kind: 'إسناد', text: ln.slice(0, 120), reason: 'القائل المذكور (' + who[1] + ') غير مؤلف المقطع المحال إليه (' + p.author + ')' });
    const t = /\sفي\s+(.+?)(?=\s*\(|\s*:)/.exec(head);
    if (p && p.title && t && !sameName(p.title, t[1])) issues.push({ kind: 'إسناد', text: ln.slice(0, 120), reason: 'الكتاب المذكور لا يطابق المقطع المحال إليه' });
  }
  const f = checkFatwa(text, ps, opts); issues.push(...f.issues);
  return { ok: issues.length === 0, issues, quotes: q.count, classes: f.classes };
}

module.exports = { verifyQuotes, compose, checkFatwa, classifyJudgment, verifyAnswer };
