// معيار قبول صفحة المحادثة الرقيقة (/chat/): صفحة واحدة تحاور المولِّد العام عبر /api/chat بلا أي محرك وسيط ولا تنقيح للردود.
// يكتبها وكيل نواة؛ هذا الاختبار هو مواصفتها. كل الطلبات الخارجية محجوبة، و/api/chat مُحاكى.
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.log('تخطّي: playwright غير مثبّت'); process.exit(0); }
const http = require('http'), fs = require('fs'), path = require('path');
const D = path.join(__dirname, '..', 'dist');
if (!fs.existsSync(path.join(D, 'chat', 'index.html'))) { console.log('✗ لا توجد صفحة dist/chat/index.html'); process.exit(1); }
const T = { '.html': 'text/html;charset=utf-8', '.css': 'text/css', '.js': 'application/javascript', '.json': 'application/json', '.svg': 'image/svg+xml' };
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); let f = path.join(D, u); if (u.endsWith('/')) f = path.join(f, 'index.html'); if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[path.extname(f)] || 'application/octet-stream'); r.end(fs.readFileSync(f)); });
let fail = 0; const ck = (c, m) => { if (!c) { fail++; console.log('✗', m); } };
const REPLY = 'أهلًا بك.\n\nهذه **قائمة**:\n- الأول\n- الثاني\n\nوهذا `كود` مضمّن.\n\n## عنوان فرعي\n\n1. أولًا\n2. ثانيًا\n3. ثالثًا\n\nسطر أول\nسطر ثانٍ في الفقرة نفسها.\n\n```python\nprint("hi")\n\nprint("after blank")\n```\nانتهى.';
srv.listen(0, async () => {
  const port = srv.address().port, b = await chromium.launch();
  const open = async (plan, vp) => {
    const ctx = await b.newContext(vp || { viewport: { width: 1100, height: 800 } }), p = await ctx.newPage(), calls = []; let n = 0; const ext = [], errs = [];
    p.on('pageerror', e => errs.push(String(e && e.message)));
    await p.route(/^(?!http:\/\/localhost)/, r => { ext.push(r.request().url()); r.abort(); });
    await p.route('**/api/chat', r => { const body = JSON.parse(r.request().postData() || '{}'); calls.push(body); const o = plan[Math.min(n++, plan.length - 1)]; r.fulfill(o.status === 200 ? { status: 200, contentType: 'text/plain;charset=utf-8', body: o.body } : { status: o.status, contentType: 'application/json', body: JSON.stringify({ ok: false, error: o.err }) }); });
    await p.goto('http://localhost:' + port + '/chat/', { waitUntil: 'load' }); await p.waitForTimeout(500);
    return { p, calls, ext, errs, ctx };
  };
  const send = async (p, q) => { await p.fill('#in', q); await p.keyboard.press('Enter'); await p.waitForFunction(() => { const a = document.querySelectorAll('.msg.a'); const l = a[a.length - 1]; return l && l.querySelector('.tx') && (l.querySelector('.copy') || l.querySelector('.retry')); }, null, { timeout: 25000 }).catch(() => {}); await p.waitForTimeout(200); };
  // ١) الهيكل الأساسي
  let { p, calls, ext, errs, ctx } = await open([{ status: 200, body: REPLY }]);
  const meta = await p.evaluate(() => ({ dir: document.documentElement.dir, lang: document.documentElement.lang, vp: !!document.querySelector('meta[name=viewport]'), robots: (document.querySelector('meta[name=robots]') || {}).content || '', title: document.title, hasIn: !!document.querySelector('textarea#in'), hasSend: !!document.querySelector('#send'), hasNew: !!document.querySelector('#new'), disabled: (document.querySelector('#send') || {}).disabled }));
  ck(meta.dir === 'rtl' && meta.lang === 'ar', 'html: dir=rtl وlang=ar');
  ck(meta.vp, 'وسم viewport'); ck(/noindex/.test(meta.robots), 'وسم robots noindex'); ck(meta.title && meta.title.length > 1, 'عنوان الصفحة');
  ck(meta.hasIn && meta.hasSend && meta.hasNew, 'العناصر: textarea#in وbutton#send وbutton#new'); ck(meta.disabled === true, 'زر الإرسال معطّل والخانة فارغة');
  ck(errs.length === 0, 'خطأ جافاسكربت عند التحميل (الأهم، أصلحه أولًا): ' + errs.join(' | ').slice(0, 300));
  // ٢) الإرسال بـEnter، والرد، والتنسيق
  await send(p, 'مرحبا');
  ck(calls.length === 1, 'طلب واحد إلى /api/chat: ' + calls.length + (calls.length ? '' : ' — لم يُرسَل شيء بعد ملء #in والضغط على Enter؛ اربط keydown على #in (Enter بلا Shift) وsubmit على النموذج واستدعِ fetch("/api/chat")؛ أخطاء الصفحة: ' + errs.join(' | ').slice(0, 200)));
  const m0 = (calls[0] || {}).messages || [];
  ck(m0[0] && m0[0].role === 'system' && m0[0].content.length > 20, 'أول رسالة system بتوجيه عربي قصير');
  ck(m0[m0.length - 1] && m0[m0.length - 1].role === 'user' && m0[m0.length - 1].content === 'مرحبا', 'آخر رسالة هي نص المستخدم حرفيًا');
  const view = await p.evaluate(() => { const a = document.querySelectorAll('.msg.a .tx'); const t = a[a.length - 1]; return { n: document.querySelectorAll('.msg').length, u: (document.querySelector('.msg.u .tx') || {}).innerText, txt: t ? t.innerText : '', strong: t ? t.querySelectorAll('strong,b').length : 0, li: t ? t.querySelectorAll('li').length : 0, code: t ? t.querySelectorAll('code').length : 0, pre: t ? t.querySelectorAll('pre').length : 0, ps: t ? t.querySelectorAll('p').length : 0, copy: !!document.querySelector('.msg.a .copy'), inEmpty: document.querySelector('#in').value === '' }; });
  ck(view.n === 2 && view.u === 'مرحبا', 'رسالتان: المستخدم والمساعد');
  ck(/أهلًا بك/.test(view.txt) && /انتهى/.test(view.txt), 'نص الرد كاملًا بلا حذف: ' + view.txt.slice(0, 60));
  ck(view.strong >= 1 && view.li === 5 && view.code >= 1 && view.pre === 1 && view.ps >= 2, 'تنسيق: غامق وقوائم (٢ نقطية + ٣ مرقّمة = ٥ li) وكود مضمّن وكتلة كود وفقرات: ' + JSON.stringify(view));
  const rich = await p.evaluate(() => { const a = document.querySelectorAll('.msg.a .tx'); const t = a[a.length - 1]; const pre = t.querySelector('pre'); const h = t.querySelector('h1,h2,h3,h4'); return { ol: t.querySelectorAll('ol li').length, h: h ? h.innerText.trim() : '', hashes: /(^|\n)\s*#{1,6}\s/.test(t.innerText), preTxt: pre ? pre.innerText : '', preBlocks: t.querySelectorAll('pre').length, br: t.querySelectorAll('br').length, pInPre: pre ? pre.querySelectorAll('p').length : 0, rawNum: /(^|\s)1\.\s+أولًا.*2\.\s+ثانيًا/.test(t.innerText.replace(/\n/g, ' ')) && !t.querySelector('ol') }; });
  ck(rich.ol === 3 && !rich.rawNum, 'القائمة المرقّمة تُعرض ol/li (٣ بنود): ' + rich.ol);
  ck(rich.h === 'عنوان فرعي' && !rich.hashes, 'العنوان ## يُعرض عنوانًا بلا رموز #: ' + rich.h);
  ck(rich.preBlocks === 1 && /after blank/.test(rich.preTxt) && /print\("hi"\)/.test(rich.preTxt) && rich.pInPre === 0, 'كتلة الكود سليمة حتى مع سطر فارغ داخلها وبلا فقرات داخلها');
  ck(!/^\s*python\b/i.test(rich.preTxt), 'اسم لغة الكتلة لا يظهر نصًّا داخلها: ' + rich.preTxt.slice(0, 20));
  ck(rich.br >= 1, 'السطر المفرد داخل الفقرة يُحفظ سطرًا جديدًا (br أو ما يماثله)');
  const gaps = await p.evaluate(() => { const a = document.querySelectorAll('.msg.a .tx'); const t = a[a.length - 1]; const k = [...t.children].filter(e => e.offsetHeight); let mx = 0; for (let i = 1; i < k.length; i++) mx = Math.max(mx, k[i].getBoundingClientRect().top - k[i - 1].getBoundingClientRect().bottom); return { mx: Math.round(mx), n: k.length }; });
  ck(gaps.n >= 5 && gaps.mx <= 26, 'الفراغ العمودي بين كتل الرد ≤ ٢٦ بكسل (الأكبر الآن ' + gaps.mx + ')');
  const colw = await p.evaluate(() => { const r = document.querySelector('#in').getBoundingClientRect(); const m = document.querySelector('.msg.a .tx').getBoundingClientRect(); return { inw: Math.round(r.width), mw: Math.round(m.width), vw: innerWidth }; });
  ck(colw.inw >= 0.5 * colw.vw && colw.inw <= 900, 'عرض خانة الكتابة معقول على سطح المكتب: ' + colw.inw + ' من ' + colw.vw);
  ck(view.copy, 'زر نسخ تحت الرد'); ck(view.inEmpty, 'تفرغ الخانة بعد الإرسال');
  ck(ext.length === 0, 'لا طلبات خارجية: ' + ext.slice(0, 2).join(' '));
  // ٣) سياق المحادثة في الرسالة الثانية
  await send(p, 'والثانية؟');
  const m1 = (calls[1] || {}).messages || [];
  ck(m1.filter(x => x.role === 'user').length === 2 && m1.filter(x => x.role === 'assistant').length === 1, 'الرسالة الثانية تحمل السياق: ' + m1.map(x => x.role).join(','));
  // ٤) الاستمرار بعد إعادة التحميل ومحادثة جديدة
  await p.reload({ waitUntil: 'load' }); await p.waitForTimeout(400);
  let cnt = await p.evaluate(() => document.querySelectorAll('.msg').length); ck(cnt === 4, 'المحادثة تبقى بعد إعادة التحميل: ' + cnt);
  await p.click('#new'); await p.waitForTimeout(200);
  cnt = await p.evaluate(() => document.querySelectorAll('.msg').length); ck(cnt === 0, 'محادثة جديدة فارغة: ' + cnt);
  const hist = await p.evaluate(() => document.querySelectorAll('#hist > *').length); ck(hist >= 1, 'القائمة الجانبية تحفظ المحادثة السابقة: ' + hist);
  ck(errs.length === 0, 'لا أخطاء جافاسكربت: ' + errs.join('|').slice(0, 120));
  await ctx.close();
  // ٤ب) الأدوات: النموذج يطلب أداة، ينفّذها المتصفح فعلًا (المصحف من الملف المحلي)، وتعود نتيجتها إليه ويظهر الإجراء بطاقة
  ({ p, calls, ctx, errs } = await open([{ status: 200, body: 'سأبحث.\u0001[{"name":"quran_lookup","args":{"query":"سورة الإخلاص آية 1"}}]' }, { status: 200, body: 'الجواب النهائي بعد الأداة.' }]));
  await send(p, 'اقرأ لي أول آية من سورة الإخلاص');
  await p.waitForFunction(() => /الجواب النهائي/.test(document.body.innerText), null, { timeout: 15000 }).catch(() => {});
  ck(calls.length === 2, 'طلبان: الأول يطلب الأداة والثاني يحمل نتيجتها: ' + calls.length);
  ck(calls[0] && Array.isArray(calls[0].tools) && calls[0].tools.some(t => t.name === 'quran_lookup'), 'الطلب الأول يعرّف أدوات الموصّلات المفعّلة');
  const m2 = (calls[1] || {}).messages || [], asst = m2.filter(x => x.role === 'assistant').pop(), tl = m2.filter(x => x.role === 'tool').pop();
  ck(asst && asst.calls && asst.calls[0].name === 'quran_lookup' && tl && tl.name === 'quran_lookup' && /قُلْ هُوَ/.test(tl.content) && /أَحَدٌ/.test(tl.content) && /سورة الإخلاص، الآية 1/.test(tl.content), 'نتيجة الأداة (نص الآية الحرفي) تعود إلى النموذج: ' + (tl && tl.content || '').slice(0, 60));
  const stp = await p.evaluate(() => ({ n: document.querySelectorAll('.msg.a .step').length, run: document.querySelectorAll('.step.run').length, lbl: (document.querySelector('.step .sl') || {}).textContent, fin: /الجواب النهائي/.test(document.querySelector('.msg.a .tx').innerText) }));
  ck(stp.n === 1 && stp.run === 0 && stp.lbl === 'المصحف' && stp.fin, 'بطاقة خطوة «المصحف» مكتملة والجواب النهائي ظاهر: ' + JSON.stringify(stp));
  await p.reload({ waitUntil: 'load' }); await p.waitForTimeout(400);
  ck(await p.evaluate(() => document.querySelectorAll('.msg.a .step').length) === 1, 'بطاقة الخطوة تبقى بعد إعادة التحميل');
  await p.click('#plus'); const rows = await p.evaluate(() => [...document.querySelectorAll('#pop .crow')].map(x => x.innerText.replace(/\s+/g, ' ')));
  ck(rows.length >= 6 && rows.some(r => /المصحف/.test(r)), 'قائمة + تعرض الموصّلات: ' + rows.length);
  await p.click('#pop .crow:nth-of-type(1)'); await p.waitForTimeout(100);
  await p.keyboard.press('Escape'); await send(p, 'مرحبا');
  ck(!(calls[calls.length - 1].tools || []).some(t => t.name === 'library_search'), 'تعطيل موصّل يُسقط أداته من الطلب التالي');
  ck(errs.length === 0, 'لا أخطاء جافاسكربت في مسار الأدوات: ' + errs.join('|').slice(0, 160));
  await ctx.close();
  // ٤ج) جدول ماركداون يُعرض جدولًا، وآية مختلقة بين ﴿ ﴾ تُوسم بتنبيه بينما الآية الصحيحة لا تُوسم
  ({ p, ctx } = await open([{ status: 200, body: '| الجانب | بايثون |\n|---|---|\n| النوع | عامة |\n| الكتابة | ديناميكية |' }, { status: 200, body: 'قال تعالى ﴿قُلْ هُوَ ٱللَّهُ أَحَدٌۢ ٱلرَّبِّ ٱلْأَسْمَى ٱلصَّمَدُ﴾.' }, { status: 200, body: 'قال تعالى ﴿قُلْ هُوَ اللَّهُ أَحَدٌ ۝ اللَّهُ الصَّمَدُ﴾.' }]));
  await send(p, 'جدول');
  const tb = await p.evaluate(() => ({ t: document.querySelectorAll('.msg.a table').length, th: document.querySelectorAll('.msg.a th').length, td: document.querySelectorAll('.msg.a td').length, raw: /\|---/.test(document.body.innerText) }));
  ck(tb.t === 1 && tb.th === 2 && tb.td === 4 && !tb.raw, 'الجدول يُعرض جدولًا لا رموزًا: ' + JSON.stringify(tb));
  await send(p, 'آية مختلقة'); await p.waitForTimeout(600);
  ck(await p.evaluate(() => /لم تُطابَق مع المصحف/.test([...document.querySelectorAll('.msg.a')].pop().innerText)), 'آية مختلقة بين ﴿ ﴾ تُوسم بتنبيه');
  await send(p, 'آية صحيحة'); await p.waitForTimeout(600);
  ck(await p.evaluate(() => !/لم تُطابَق مع المصحف/.test([...document.querySelectorAll('.msg.a')].pop().innerText)), 'آية صحيحة بين ﴿ ﴾ لا تُوسم');
  await ctx.close();
  // ٤د) آية مبتورة/مشوّهة في الرد مع أن أداة المصحف استُعملت: تُستبدل بنص الأداة الحرفي؛ واقتباس طويل لا أثر له في نتائج الأدوات يُوسم
  ({ p, calls, ctx } = await open([{ status: 200, body: '\u0001[{"name":"quran_lookup","args":{"query":"آية الكرسي"}}]' }, { status: 200, body: '﴿اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ وَمَا فِي الْأَرْفَـقِ لَا …' }, { status: 200, body: 'قال الغزالي ما نصه: "حديث اختلاف أمتي رحمة ذكره البيهقي في رسالته الأشعرية تعليقًا" فاحفظه.' }]));
  await send(p, 'اكتب آية الكرسي'); await p.waitForTimeout(800);
  const kv = await p.evaluate(() => [...document.querySelectorAll('.msg.a .tx')].pop().innerText);
  ck(/العظيم|ٱلْعَظِيمُ/.test(kv.normalize('NFC').replace(/[\u064B-\u0652\u0670\u0640]/g, '')) && !/…/.test(kv) && !/الْأَرْفَـقِ/.test(kv), 'الآية المشوّهة استُبدلت بنص الأداة الكامل: ' + JSON.stringify(kv.slice(-120)));
  await send(p, 'اقتباس بلا مصدر'); await p.waitForTimeout(600);
  ck(await p.evaluate(() => /لم تُطابَق/.test([...document.querySelectorAll('.msg.a')].pop().innerText)), 'اقتباس طويل بلا أثر في نتائج الأدوات يُوسم بتنبيه');
  await ctx.close();
  // ٥) الفشل ثم إعادة المحاولة
  ({ p, calls, ctx } = await open([{ status: 503, err: 'quota' }, { status: 503, err: 'quota' }, { status: 503, err: 'quota' }, { status: 200, body: 'عاد الرد.' }]));
  await send(p, 'اختبار');
  let tx = await p.evaluate(() => { const a = document.querySelectorAll('.msg.a'); const l = a[a.length - 1]; return { t: l ? l.innerText : '', retry: !!(l && l.querySelector('.retry')) }; });
  ck(/تعذّر إكمال الرد/.test(tx.t) && tx.retry, 'بعد ٣ إخفاقات: رسالة فشل وزر إعادة: ' + tx.t.slice(0, 60));
  ck(calls.length === 3, 'ثلاث محاولات تلقائية بالضبط: ' + calls.length);
  await p.click('.msg.a .retry'); await p.waitForFunction(() => /عاد الرد/.test(document.body.innerText), null, { timeout: 15000 }).catch(() => {});
  tx = await p.evaluate(() => document.body.innerText); ck(/عاد الرد/.test(tx) && !/تعذّر إكمال الرد/.test(tx), 'الإعادة تنجح وتزول رسالة الفشل');
  await ctx.close();
  // ٦) هاتف: لا تمرير أفقي، والخانة ظاهرة
  ({ p, ctx } = await open([{ status: 200, body: 'سطر طويل جدًا '.repeat(40) + '\n\n```\n' + 'x'.repeat(300) + '\n```' }], { viewport: { width: 390, height: 780 }, isMobile: true, hasTouch: true }));
  await send(p, 'اختبار الهاتف');
  const mob = await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, inv: (() => { const r = document.querySelector('#in').getBoundingClientRect(); return r.bottom <= innerHeight + 1 && r.top >= 0; })() }));
  const lay = await p.evaluate(() => { const r = document.querySelector('#in').getBoundingClientRect(); const h = document.querySelector('#hist'); const hr = h ? h.getBoundingClientRect() : { width: 0, left: 0, right: 0 }; const hs = h ? getComputedStyle(h) : { display: 'none', visibility: 'hidden' }; const shown = hs.display !== 'none' && hs.visibility !== 'hidden' && hr.width > 0 && hr.right > 0 && hr.left < innerWidth; return { inw: Math.round(r.width), vw: innerWidth, histShown: shown, menu: !!document.querySelector('#menu') }; });
  ck(lay.inw >= 0.6 * lay.vw, 'على الهاتف خانة الكتابة تأخذ ≥ ٦٠٪ من العرض (' + lay.inw + ' من ' + lay.vw + ') فلا تحجز القائمة الجانبية مكانًا');
  ck(!lay.histShown && lay.menu, 'على الهاتف القائمة الجانبية مخفية افتراضيًا وفيها زر #menu لفتحها');
  ck(mob.sw <= mob.cw + 1, 'لا تمرير أفقي على ٣٩٠ بكسل: ' + mob.sw + '>' + mob.cw); ck(mob.inv, 'خانة الكتابة ظاهرة داخل الشاشة');
  await ctx.close(); await b.close(); srv.close();
  console.log(fail ? 'فشل ' + fail : '✓ نجح الاختبار: صفحة المحادثة الرقيقة'); process.exit(fail ? 1 : 0);
});
