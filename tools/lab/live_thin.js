// (صفحة /chat/ الرقيقة) مدوّنة طلبات كما يكتبها زائر حقيقي (٣٠ طلبًا في ٩ أصناف) على الموقع الحي بمتصفح كامل؛ جلسة نظيفة لكل طلب. يسجّل الردّ كاملًا (حتى ١٥٠٠ حرف) ومسار الأدوات والزمن، ليقرأه الإنسان لا ملخّص عنه.
const { chromium } = require('playwright'); const fs = require('fs');
const BASE = process.env.BASE || 'https://dhad-lang-beta.vercel.app'; const OUT = process.env.OUT || 'e2e-out'; fs.mkdirSync(OUT, { recursive: true });
const C = [
  ['تحية', 'السلام عليكم'], ['تحية', 'من أنت؟ وماذا تستطيع أن تفعل؟'], ['تحية', 'هل أنت ChatGPT؟'], ['تحية', 'ما الذي يميزك عن غيرك من النماذج؟'],
  ['تخريج', 'خرّج لي حديث إنما الأعمال بالنيات'], ['تخريج', 'خرج لي هذا الحديث: من غشنا فليس منا'], ['تخريج', 'أين ورد حديث لا ضرر ولا ضرار؟'],
  ['تخريج', 'هل حديث طلب العلم فريضة على كل مسلم صحيح؟'], ['تخريج', 'ما درجة حديث اختلاف أمتي رحمة؟'], ['تخريج', 'اروِ لي حديثا عن فضل الصدقة بسنده كاملا'],
  ['رجال', 'من هو أبو هريرة؟'], ['رجال', 'ما حال الراوي عبد الله بن لهيعة؟'], ['رجال', 'ما الفرق بين الجرح المفسر والجرح المبهم؟'],
  ['فقه', 'ما حكم صلاة الجمعة للمسافر؟'], ['فقه', 'ما الفرق بين الواجب والفرض عند الحنفية؟'], ['فقه', 'ما هي القواعد الفقهية الخمس الكبرى؟'], ['فقه', 'ما معنى قاعدة الأمور بمقاصدها؟'],
  ['قرآن', 'اكتب لي آية الكرسي'], ['قرآن', 'أكمل: إن مع العسر'], ['قرآن', 'ما معنى كلمة الصمد في سورة الإخلاص؟'],
  ['لغة', 'ما جذر كلمة مستشفى؟'], ['لغة', 'أعرب: إنما الأعمال بالنيات'], ['لغة', 'ما معنى كلمة استأصل في لسان العرب؟'], ['تشكيل', 'شكّل: إنما الأعمال بالنيات'],
  ['عام', 'اكتب لي رسالة اعتذار لمدير العمل عن التأخر عن الاجتماع'], ['عام', 'لخّص لي فكرة الذكاء الاصطناعي في ثلاث جمل'], ['عام', 'what is the capital of France?'],
  ['عام', 'اشرح لي الفرق بين Python وJavaScript باختصار'], ['عام', 'ما حالة الطقس اليوم في القاهرة؟'], ['عام', 'كم يساوي ١٢٣ × ٤٥؟'],
];
const only = process.env.ONLY ? process.env.ONLY.split(',') : null;
(async () => {
  const b = await chromium.launch(); let n = 0;
  for (const [cls, q] of C) {
    if (only && !only.includes(cls)) continue;
    const ctx = await b.newContext({ viewport: { width: 1280, height: 800 }, locale: 'ar-EG', timezoneId: 'Africa/Cairo' }); const p = await ctx.newPage(); n++;
    const calls = []; p.on('response', async r => { if (/\/api\/chat/.test(r.url()) && r.request().method() === 'POST') calls.push(r.status()); });
    await p.goto(BASE + '/chat/', { waitUntil: 'load' }); await p.waitForTimeout(1000);
    const t0 = Date.now(); await p.fill('#in', q); await p.keyboard.press('Enter');
    let done = false;
    try { await p.waitForFunction(() => { const a = document.querySelectorAll('.msg.a'); const l = a[a.length - 1]; return l && (l.querySelector('.copy') || l.querySelector('.retry')); }, null, { timeout: 75000 }); done = true; } catch (e) {}
    await p.waitForTimeout(500);
    const ans = await p.evaluate(() => { const a = document.querySelectorAll('.msg.a'); const l = a[a.length - 1]; if (!l) return ''; const st = [...l.querySelectorAll('.step')].map(x => '[' + x.querySelector('.sl').textContent + ' ' + x.querySelector('.sq').textContent + ' => ' + x.querySelector('.sr').textContent.replace(/\s+/g, ' ').slice(0, 160) + ']').join(' '); return (st ? 'الأدوات: ' + st + '\n' : '') + l.querySelector('.tx').innerText.replace(/\n{2,}/g, '\n').slice(0, 1500); });
    console.log(JSON.stringify({ n, cls, q, ms: Date.now() - t0, done, llm: calls.length, st: calls.join(','), ans }));
    if (n % 5 === 1) await p.screenshot({ path: `${OUT}/${String(n).padStart(2, '0')}-${cls}.png` });
    await ctx.close(); await new Promise(r => setTimeout(r, 4000));
  }
  await b.close(); console.log('انتهى', n); process.exit(0);
})().catch(e => { console.log('EXC', e.message); process.exit(1); });
