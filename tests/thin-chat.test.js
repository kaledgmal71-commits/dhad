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
  ck(lay.inw >= 0.7 * lay.vw, 'على الهاتف خانة الكتابة تأخذ ≥ ٧٠٪ من العرض (' + lay.inw + ' من ' + lay.vw + ') فلا تحجز القائمة الجانبية مكانًا');
  ck(!lay.histShown && lay.menu, 'على الهاتف القائمة الجانبية مخفية افتراضيًا وفيها زر #menu لفتحها');
  ck(mob.sw <= mob.cw + 1, 'لا تمرير أفقي على ٣٩٠ بكسل: ' + mob.sw + '>' + mob.cw); ck(mob.inv, 'خانة الكتابة ظاهرة داخل الشاشة');
  await ctx.close(); await b.close(); srv.close();
  console.log(fail ? 'فشل ' + fail : '✓ نجح الاختبار: صفحة المحادثة الرقيقة'); process.exit(fail ? 1 : 0);
});
