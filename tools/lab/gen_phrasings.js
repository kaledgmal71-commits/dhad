// يولّد صياغات طبيعية متنوعة لكل أداة (سؤال←أداة) عبر وسيط الموقع الحي، بلا أي اسم راوٍ ولا نص كتاب: نص التوجيه وصفٌ لمهمة الأداة فقط، والصياغات قوالب فيها مواضع {n}/{m}/{lx}/{r}.
// التشغيل: live-e2e (script=gen_phrasings.js)؛ يطبع لكل نداء سطرًا «PHR {json}» في السجلّ ثم يُستخلص إلى tools/lab/phrasings.json.
const TOOLS = {
  'حال_الراوي': { ph: ['{n}'], what: 'يطلب فيها السائل الحكم على راوٍ من رواة الحديث (ثقة أم ضعيف، رتبته عند ابن حجر، طبقته، درجته) ويرد اسم الراوي في الموضع {n}' },
  'أقوال_النقاد': { ph: ['{n}'], what: 'يطلب فيها السائل نقل أقوال أئمة الجرح والتعديل وعبارات النقاد المنقولة عن راوٍ بعينه (من وثّقه ومن ضعّفه وماذا قالوا فيه) ويرد اسم الراوي في الموضع {n}' },
  'تخريج': { ph: ['{m}'], what: 'يطلب فيها السائل تخريج حديث، أي معرفة الكتب والمصادر التي رُوي فيها، ويرد متن الحديث في الموضع {m}' },
  'معجم': { ph: ['{lx}', '{r}'], what: 'يطلب فيها السائل ما ورد في مادة (جذر) لغوية من معجم عربي بعينه، ويرد اسم المعجم في الموضع {lx} والجذر في الموضع {r}' },
};
const STYLES = { formal: 'فصحى رسمية كما يكتب طالب علم', masri: 'عامية مصرية', gulf: 'عامية خليجية وشامية', keywords: 'مختصرة كعبارة بحث بكلمات مفتاحية بلا أفعال', context: 'سؤال طويل يسبقه سياق قصير (كأن السائل يقرأ في كتاب أو يحضّر درسًا)', polite: 'طلب مهذب بصيغة الأمر', wh: 'استفهام بأدوات متنوعة (هل، ما، من، كيف، أين، لماذا)' };
function valid(items, tool, known) {
  const need = TOOLS[tool].ph, seen = new Set(known || []), out = [];
  for (let s of items || []) {
    if (typeof s !== 'string') continue; s = s.replace(/\s+/g, ' ').trim();
    if (s.length < 6 || s.length > 160 || seen.has(s)) continue;
    const found = s.match(/\{[^}]*\}/g) || [];
    if (found.length !== need.length || need.some(p => s.split(p).length !== 2)) continue;
    seen.add(s); out.push(s);
  }
  return out;
}
function extract(txt) { const m = String(txt).replace(/```(?:json)?/g, '').match(/\[[\s\S]*\]/); if (!m) return []; try { return JSON.parse(m[0]); } catch (e) { return []; } }
function prompt(tool, style) {
  const T = TOOLS[tool];
  return 'أريد ٢٥ صياغة مختلفة جذريًّا في البنية والمفردات لسؤال ' + T.what + '. الأسلوب المطلوب: ' + STYLES[style] + '. اكتب كل صياغة قالبًا يحوي المواضع المذكورة حرفيًّا بين أقواس معقوفة، مرة واحدة لكل موضع، ولا تكتب أي اسم حقيقي. لا تكرّر. أعد مصفوفة JSON من النصوص فقط بلا أي شرح.';
}
module.exports = { TOOLS, STYLES, valid, extract, prompt };
if (require.main === module) (async () => {
  const BASE = process.env.BASE || 'https://dhad-lang-beta.vercel.app', all = [];
  async function ask(p) {
    for (let k = 0; k < 5; k++) {
      try { const r = await fetch(BASE + '/api/chat', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ messages: [{ role: 'user', content: p }], tier: 'deep' }) }); if (r.ok) return await r.text(); console.log('حالة', r.status, k); } catch (e) { console.log('شبكة', String(e).slice(0, 60)); }
      await new Promise(r => setTimeout(r, 6000 * (k + 1)));
    }
    return '';
  }
  for (const tool of Object.keys(TOOLS)) for (const style of Object.keys(STYLES)) {
    const known = all.filter(x => x.tool === tool).flatMap(x => x.items), txt = await ask(prompt(tool, style)), items = valid(extract(txt), tool, known);
    all.push({ tool, style, items }); console.log('PHR ' + JSON.stringify({ tool, style, items })); console.log(tool, style, items.length, '(خام', extract(txt).length + ')');
  }
  console.log('المجموع', all.reduce((a, x) => a + x.items.length, 0));
})();
