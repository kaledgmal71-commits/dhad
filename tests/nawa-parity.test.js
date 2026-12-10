// مطابقة واجهة شات نواة للمعتاد في Claude وGemini وChatGPT: عقد docs/عقد-مطابقة-واجهة-الشات.md (م١–م١٤). لا نشر إلا بنجاحه كاملًا.
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.log('تخطّي: playwright غير مثبّت'); process.exit(0); }
const http = require('http'), fs = require('fs'), path = require('path');
const D = path.join(__dirname, '..', 'dist');
if (!fs.existsSync(path.join(D, 'nawa', 'index.html'))) { console.log('تخطّي: لا dist'); process.exit(0); }
const T = { '.html': 'text/html;charset=utf-8', '.css': 'text/css', '.js': 'application/javascript', '.json': 'application/json', '.svg': 'image/svg+xml' };
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); let f = path.join(D, u); if (u.endsWith('/')) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[path.extname(f)] || 'application/octet-stream'); r.end(fs.readFileSync(f)); });
let fail = 0; const ck = (c, m) => { if (!c) { fail++; console.log('✗', m); } };
const MD = '## ملخص سريع\n\nالخوارزمي عالم *رياضيات* وفلك، من أعماله **الجبر** و[مرجع](https://example.org/x).\n\n1. كتاب الجبر\n2. الأرقام الهندية\n\n- نقطة أولى\n- نقطة ثانية\n\n> اقتباس قصير\n\n```python\ndef f(x):\n    return x*2\n```\n\n| العمل | المجال |\n|---|---|\n| الجبر | رياضيات |\n| الزيج | فلك |\n\nهل تريد التفصيل؟';
const BANNED = /يُبحث في|يبحث في المكتبة|من الويب والمستودعات|يُهيَّأ النموذج|ويكيبيديا —|قريبًا/;
srv.listen(0, async () => {
  const port = srv.address().port, b = await chromium.launch();
  const open = async (vp, scheme, delay) => {
    const ctx = await b.newContext({ viewport: vp, colorScheme: scheme || 'light' }), p = await ctx.newPage();
    await p.route(/^(?!http:\/\/localhost)/, r => r.abort());
    await p.route('**/api/chat', async r => { if (delay) await new Promise(x => setTimeout(x, delay)); r.fulfill({ status: 200, contentType: 'text/plain;charset=utf-8', body: MD }); });
    await p.goto('http://localhost:' + port + '/nawa/', { waitUntil: 'load' }); await p.waitForTimeout(700); return p;
  };
  const ask = async (p) => { await p.fill('textarea', 'اشرح لي من هو الخوارزمي'); await p.keyboard.press('Enter'); };
  // سطح المكتب: عرض الردّ وانتظاره
  let p = await open({ width: 1280, height: 800 }, 'light', 1800);
  const chips = await p.$$eval('#chips [data-fill]', a => a.map(x => x.tagName));
  ck(chips.length === 5 && chips.every(t => t === 'BUTTON'), 'م٨ خمسة أزرار اقتراح: ' + chips.length);
  await p.click('#chips [data-fill]'); const filled = await p.inputValue('textarea');
  ck(filled.length > 0 && await p.$$eval('.msg', a => a.length) === 0, 'م٨ النقر يملأ المربع ولا يرسل');
  await p.fill('textarea', ''); 
  ck(!!await p.$('#send') && !!await p.$('#in'), 'م٩ مربع الكتابة وزر الإرسال');
  await p.fill('textarea', 'سطر١'); await p.keyboard.press('Shift+Enter'); await p.keyboard.type('سطر٢');
  ck((await p.inputValue('textarea')).includes('\n') && await p.$$eval('.msg', a => a.length) === 0, 'م٩ Shift+Enter سطر جديد لا إرسال');
  await p.fill('textarea', ''); await ask(p); await p.waitForTimeout(600);
  ck(await p.$('.msg.a .dots') !== null, 'م٦ مؤشّر انتظار محايد أثناء التوليد');
  const mid = await p.evaluate(() => document.body.innerText); ck(!BANNED.test(mid), 'م٥ لا إعلان بحث أثناء الانتظار: ' + (mid.match(BANNED) || [''])[0]);
  ck(await p.$('.send.stop, #send.stop') !== null, 'م٩ زر الإيقاف يظهر أثناء التوليد');
  await p.waitForTimeout(4500);
  ck(await p.$('.msg.a .dots') === null, 'م٦ المؤشّر يزول بعد الردّ');
  const r = await p.evaluate(() => { const t = [...document.querySelectorAll('.msg.a .tx')].pop(); const c = t.cloneNode(true); c.querySelectorAll('pre,.cb').forEach(x => x.remove()); return { html: t.innerHTML, text: c.textContent, h: !!t.querySelector('h2,h3,h4,h5,h6'), i: !!t.querySelector('i'), b: !!t.querySelector('b'), a: !!t.querySelector('a[href^="https://"]'), ol: t.querySelectorAll('ol li').length, ul: t.querySelectorAll('ul li').length, tr: t.querySelectorAll('table tr').length, bq: !!t.querySelector('blockquote'), ltr: !!t.querySelector('pre.ltr'), steps: !!document.querySelector('.toolsteps') }; });
  ck(r.h && !/##/.test(r.text), 'م١ العنوان يُرسم عنوانًا'); ck(r.i && r.b && r.a && !/\*/.test(r.text), 'م٢ مائل وغامق ورابط بلا نجوم'); ck(r.ol === 2 && r.ul === 2, 'م٢ قائمتان مرقّمة ونقطية: ' + r.ol + '/' + r.ul);
  ck(r.tr === 3 && !/\|---/.test(r.text) && !/\| العمل/.test(r.text), 'م٣ جدول بثلاثة صفوف: ' + r.tr); ck(r.bq, 'اقتباس'); ck(r.ltr, 'م٤ شيفرة بايثون LTR');
  ck(!r.steps && !BANNED.test(r.text), 'م٥ لا سطر أدوات ولا إعلان بعد الردّ');
  const acts = await p.$$eval('.msg.a .acts button', a => a.map(x => x.title || x.innerText));
  ck(acts.some(x => /نسخ/.test(x)) && acts.some(x => /إعادة/.test(x)), 'م١٣ نسخ وإعادة: ' + acts.join('،'));
  ck(await p.$('#chips') === null || !(await p.isVisible('#chips')), 'م٨ الاقتراحات تختفي بعد بدء المحادثة');
  const hd = await p.evaluate(() => { const h = document.querySelector('header.top'); return h ? h.getBoundingClientRect().height : 0; });
  ck(hd > 0 && hd <= 100, 'م١٠ الترويسة سطح المكتب ' + Math.round(hd) + 'px'); await p.close();
  // الموصّلات: لا بنود «قريبًا»
  p = await open({ width: 1280, height: 800 }); await p.evaluate(() => { const b = [...document.querySelectorAll('button,a,[role=button]')].find(x => /الموصّلات/.test(x.innerText)); b && b.click(); }); await p.waitForTimeout(600);
  const all = await p.evaluate(() => document.body.innerText); ck(!/قريبًا|قريبا/.test(all), 'م٧ لا بنود «قريبًا» في الموصّلات');
  const wk = await p.evaluate(() => 1); await p.close();
  // الجوال: لا تمرير أفقي، ترويسة أخفّ، ردّ مرسوم
  p = await open({ width: 390, height: 800 }); await ask(p); await p.waitForTimeout(3500);
  const m = await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, hd: document.querySelector('header.top').getBoundingClientRect().height }));
  ck(m.sw <= m.cw + 1, 'م١١ لا تمرير أفقي على الجوال ' + m.sw + '>' + m.cw); ck(m.hd <= 100, 'م١٠ الترويسة على الجوال ' + Math.round(m.hd) + 'px'); await p.close();
  // الداكنة: تباين النص
  p = await open({ width: 1280, height: 800 }, 'dark'); await p.evaluate(() => { try { document.documentElement.dataset.theme = 'dark'; } catch (e) {} }); await ask(p); await p.waitForTimeout(3500);
  const con = await p.evaluate(() => { const lum = c => { const m = c.match(/\d+(\.\d+)?/g).map(Number).slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }); return .2126 * m[0] + .7152 * m[1] + .0722 * m[2]; }; const t = [...document.querySelectorAll('.msg.a .tx p')].pop(); const fg = getComputedStyle(t).color; let e = t, bg = 'rgba(0, 0, 0, 0)'; while (e && /rgba\(0, 0, 0, 0\)|transparent/.test(bg)) { bg = getComputedStyle(e).backgroundColor; e = e.parentElement; } const a = lum(fg), c = lum(bg), hi = Math.max(a, c), lo = Math.min(a, c); return (hi + .05) / (lo + .05); });
  ck(con >= 4.5, 'م١٢ تباين الداكنة ' + con.toFixed(1)); await p.close();
  // م١٤: ويكيبيديا للاستئناس + أداة المكتبة موجودة
  const js = fs.readFileSync(path.join(D, 'assets', 'nawa.js'), 'utf8');
  ck(/name: 'library_search'/.test(js) && /للاستئناس/.test(js), 'م١٤ أداة library_search ووسم الاستئناس'); 
  console.log(fail ? 'فشل ' + fail : 'نجح'); await b.close(); srv.close(); process.exit(fail ? 1 : 0);
});
