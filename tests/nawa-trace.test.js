// قناة التتبّع: مغلقة افتراضيًا؛ تعمل بالموافقة؛ لا تسجّل المحادثات المؤقتة؛ وتسجّل الأدوات والزمن والمسار.
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.log('تخطّي: playwright غير مثبّت'); process.exit(0); }
const http = require('http'), fs = require('fs'), path = require('path');
const D = path.join(__dirname, '..', 'dist');
if (!fs.existsSync(path.join(D, 'nawa', 'index.html'))) { console.log('تخطّي: لا dist'); process.exit(0); }
const T = { '.html': 'text/html;charset=utf-8', '.css': 'text/css', '.js': 'application/javascript', '.json': 'application/json', '.svg': 'image/svg+xml' };
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); let f = path.join(D, u); if (u.endsWith('/')) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[path.extname(f)] || 'application/octet-stream'); r.end(fs.readFileSync(f)); });
let fail = 0; const ck = (c, m) => { if (!c) { fail++; console.log('✗', m); } };
srv.listen(0, async () => {
  const port = srv.address().port, b = await chromium.launch();
  const open = async qs => {
    const p = await b.newPage(), posts = [];
    await p.route('**/api/chat', r => r.fulfill({ status: 200, contentType: 'text/plain;charset=utf-8', body: 'أهلًا بك، أنا نواة.' }));
    await p.route('**/rest/v1/nawa_trace', r => { try { posts.push(JSON.parse(r.request().postData())); } catch (e) {} r.fulfill({ status: 201, body: '' }); });
    await p.route(/^(?!http:\/\/localhost)(?!https:\/\/pacucdvobiwcigcuyvbr)/, r => r.abort());
    await p.goto('http://localhost:' + port + '/nawa/' + (qs || ''), { waitUntil: 'load' }); await p.waitForTimeout(700);
    return { p, posts };
  };
  const say = async (p, q) => { await p.fill('textarea', q); await p.keyboard.press('Enter'); await p.waitForTimeout(4500); };
  // ١) مغلقة افتراضيًا
  let { p, posts } = await open('');
  await say(p, 'مرحبا');
  ck(posts.length === 0, 'لا تسجيل افتراضيًا: ' + posts.length);
  // ٢) ?trace=1 يفعّلها وتُسجَّل الدورة بسؤالها وجوابها وزمنها
  await p.close(); ({ p, posts } = await open('?trace=1'));
  await say(p, 'مرحبا');
  ck(posts.length === 1, 'دورة واحدة مسجّلة: ' + posts.length);
  const x = posts[0] || {}, bd = x.body || {};
  ck(x.kind === 'turn' && /^n[a-z0-9]{4,}/.test(x.sid || ''), 'النوع والمعرّف: ' + x.kind + ' ' + x.sid);
  ck(bd.q === 'مرحبا' && /أنا نواة/.test(bd.a || ''), 'السؤال والجواب مسجّلان: ' + JSON.stringify(bd).slice(0, 160));
  ck(typeof bd.ms === 'number' && bd.ms >= 0 && Array.isArray(bd.tools) && Array.isArray(bd.plan), 'الزمن والأدوات والخطة موجودة');
  // ٣) المحادثة المؤقتة لا تُسجَّل أبدًا
  const n0 = posts.length;
  await p.click('button[title="محادثة مؤقتة"]'); await p.waitForTimeout(500);
  ck(await p.evaluate(() => !!document.querySelector('.tempbadge')), 'وضع المحادثة المؤقتة فعّال');
  await say(p, 'سؤال في محادثة مؤقتة');
  ck(posts.length === n0, 'المؤقتة لا تُسجَّل: ' + (posts.length - n0));
  // ٤) إيقاف المشاركة من الإعدادات (trace=0) يوقف التسجيل
  await p.close(); ({ p, posts } = await open('?trace=0'));
  await say(p, 'مرحبا');
  ck(posts.length === 0, 'trace=0 يوقف التسجيل: ' + posts.length);
  await p.close(); await b.close(); srv.close();
  console.log(fail ? '✗ فشل ' + fail : '✓ نجح الاختبار: قناة التتبّع');
  process.exit(fail ? 1 : 0);
});
