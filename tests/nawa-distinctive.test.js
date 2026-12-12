// يحفظ ما تتميّز به نواة عن غيرها: لا تُحذف عند مطابقة الواجهة لواجهات الحوار المعتادة.
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.log('تخطّي: playwright غير مثبّت'); process.exit(0); }
const http = require('http'), fs = require('fs'), path = require('path');
const D = path.join(__dirname, '..', 'dist'); if (!fs.existsSync(path.join(D, 'nawa', 'index.html'))) { console.log('تخطّي: لا dist'); process.exit(0); }
const T = { '.html': 'text/html;charset=utf-8', '.css': 'text/css', '.js': 'application/javascript', '.json': 'application/json', '.svg': 'image/svg+xml' };
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); let f = path.join(D, u); if (u.endsWith('/')) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[path.extname(f)] || 'application/octet-stream'); r.end(fs.readFileSync(f)); });
let fail = 0; const ck = (c, m) => { if (!c) { fail++; console.log('✗', m); } };
srv.listen(0, async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1280, height: 800 } });
  await p.route(/^(?!http:\/\/localhost)/, r => r.abort());
  await p.route('**/api/chat', r => r.fulfill({ status: 200, contentType: 'text/plain;charset=utf-8', body: 'أهلًا.\n\n```python\nprint(1)\n```' }));
  await p.goto('http://localhost:' + srv.address().port + '/nawa/', { waitUntil: 'load' }); await p.waitForTimeout(900);
  ck(await p.evaluate(() => document.querySelectorAll('.layers .ly,.ly').length >= 2), 'مبدّل الطبقتين نواة/ضاد');
  ck(await p.evaluate(() => !!document.querySelector('.modepill')), 'نطاق البحث (الاثنان)');
  await p.fill('#in', 'مرحبا'); await p.keyboard.press('Enter'); for (let i = 0; i < 40; i++) { await p.waitForTimeout(250); if (await p.evaluate(() => /شغّل/.test(document.querySelector('#col').innerText))) break; } await p.waitForTimeout(300);
  const t = await p.evaluate(() => document.querySelector('#col').innerText);
  ck(/شغّل/.test(t) && /افتح في المحرر/.test(t), 'كتلة الشيفرة: تشغيل وفتح في المحرر');
  ck(/المسار/.test(t), 'زر المسار (محركات نواة)');
  const js = fs.readFileSync(path.join(D, 'assets', 'nawa.js'), 'utf8');
  ['diacritize', 'fiqh_search', 'morph_analyze', 'quran_lookup', 'library_search', 'للاستئناس'].forEach(k => ck(js.includes(k), 'أداة/وسم متميّز: ' + k));
  await b.close(); srv.close(); console.log(fail ? '✗ فشل ' + fail : '✓ نجح الاختبار: خصائص نواة المتميزة محفوظة'); process.exit(fail ? 1 : 0);
});
