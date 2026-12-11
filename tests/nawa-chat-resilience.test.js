// صمود الشات أمام ازدحام الخدمة المجانية: الأعطال العابرة (502 upstream و503 quota) تُعاد تلقائيًا ولا تظهر «فشل التوليد»،
// والرفض اللحظي للحصة لا يوقف الشات في الصفحة؛ أما غياب المفتاح فيبقى رفضًا نهائيًا. (اختبار مأخوذ من إخفاق حقيقي: مرحبا ← فشل التوليد)
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.log('تخطّي: playwright غير مثبّت'); process.exit(0); }
const http = require('http'), fs = require('fs'), path = require('path');
const D = path.join(__dirname, '..', 'dist');
if (!fs.existsSync(path.join(D, 'nawa', 'index.html'))) { console.log('تخطّي: لا dist'); process.exit(0); }
const T = { '.html': 'text/html;charset=utf-8', '.css': 'text/css', '.js': 'application/javascript', '.json': 'application/json', '.svg': 'image/svg+xml' };
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); let f = path.join(D, u); if (u.endsWith('/')) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[path.extname(f)] || 'application/octet-stream'); r.end(fs.readFileSync(f)); });
let fail = 0; const ck = (c, m) => { if (!c) { fail++; console.log('✗', m); } };
srv.listen(0, async () => {
  const port = srv.address().port, b = await chromium.launch();
  const open = async plan => {
    const p = await b.newPage(), seen = []; let n = 0;
    await p.route(/^(?!http:\/\/localhost)/, r => r.abort());
    await p.route('**/api/chat', r => { const o = plan[Math.min(n++, plan.length - 1)]; seen.push(o.status); r.fulfill(o.status === 200 ? { status: 200, contentType: 'text/plain;charset=utf-8', body: o.body } : { status: o.status, contentType: 'application/json', body: JSON.stringify({ ok: false, error: o.err }) }); });
    await p.goto('http://localhost:' + port + '/nawa/', { waitUntil: 'load' }); await p.waitForTimeout(700);
    return { p, seen };
  };
  const say = async (p, q, ms) => { await p.fill('textarea', q); await p.keyboard.press('Enter'); await p.waitForTimeout(ms); return p.evaluate(() => [...document.querySelectorAll('.tx')].map(x => x.innerText).join(' ¦ ')); };
  // ١) فشلان متتاليان ثم نجاح: تظهر الإجابة بلا «فشل»
  let { p, seen } = await open([{ status: 502, err: 'upstream' }, { status: 503, err: 'quota' }, { status: 200, body: 'أهلًا بك، أنا نواة.' }]);
  let t = await say(p, 'مرحبا', 9000);
  ck(/أهلًا بك، أنا نواة/.test(t), 'الإجابة تظهر بعد إعادة المحاولة التلقائية: ' + t.slice(0, 80));
  ck(!/فشل التوليد|فشل/.test(t), 'لا تظهر رسالة فشل: ' + t.slice(0, 80));
  ck(seen.length === 3, 'ثلاث محاولات بالضبط: ' + seen.join(','));
  // ٢) الرفض اللحظي للحصة ثلاث مرات لا يوقف الشات: الرسالة التالية تنجح
  await p.close();
  ({ p, seen } = await open([{ status: 503, err: 'quota' }, { status: 503, err: 'quota' }, { status: 503, err: 'quota' }, { status: 200, body: 'عاد الشات.' }]));
  t = await say(p, 'مرحبا', 9000);
  ck(/تعذّر إكمال الرد/.test(t), 'بعد استنفاد المحاولات يظهر الفشل القابل للإعادة: ' + t.slice(0, 80));
  t = await say(p, 'كيف حالك؟', 5000);
  ck(/عاد الشات/.test(t) && !/نموذج مفتوح الأوزان على جهازك/.test(t), 'الحصة اللحظية لا تعطّل الشات في الصفحة: ' + t.slice(0, 120));
  await p.close();
  // ٣) غياب المفتاح رفض نهائي بلا إعادة
  ({ p, seen } = await open([{ status: 503, err: 'nokey' }]));
  await say(p, 'مرحبا', 3500);
  ck(seen.length === 1, 'غياب المفتاح لا يُعاد: ' + seen.join(','));
  await p.close(); await b.close(); srv.close();
  console.log(fail ? '✗ فشل ' + fail : '✓ نجح الاختبار: صمود الشات أمام الازدحام');
  process.exit(fail ? 1 : 0);
});
