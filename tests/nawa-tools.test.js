// حلقة أدوات الموصّلات في الشات: النموذج يطلب أداة (ويكيبيديا) فينفّذها المتصفح وتعود النتيجة إليه، ثم يظهر الردّ النهائي وسطر الأداة.
let chromium; try { ({ chromium } = require('playwright')); } catch (e) { console.log('تخطّي: playwright غير مثبّت'); process.exit(0); }
const http = require('http'), fs = require('fs'), path = require('path');
const D = path.join(__dirname, '..', 'dist');
if (!fs.existsSync(path.join(D, 'nawa', 'index.html'))) { console.log('تخطّي: لا dist'); process.exit(0); }
const T = { '.html': 'text/html;charset=utf-8', '.css': 'text/css', '.js': 'application/javascript', '.json': 'application/json', '.svg': 'image/svg+xml' };
const srv = http.createServer((q, r) => { let u = decodeURIComponent(q.url.split('?')[0]); let f = path.join(D, u); if (u.endsWith('/')) f = path.join(f, 'index.html'); if (!fs.existsSync(f)) { r.statusCode = 404; return r.end(); } r.setHeader('content-type', T[path.extname(f)] || 'application/octet-stream'); r.end(fs.readFileSync(f)); });
let fail = 0; const ck = (c, m) => { if (!c) { fail++; console.log('✗', m); } };
srv.listen(0, async () => {
  const port = srv.address().port, b = await chromium.launch(), reqs = [];
  const run = async (prefs, prompt, fn) => {
    const p = await b.newPage(); reqs.length = 0;
    await p.addInitScript(v => { try { if (v) localStorage.setItem('nawa.src', JSON.stringify(v)); } catch (e) {} }, prefs);
    await p.route(/^(?!http:\/\/localhost)/, r => r.abort());
    await p.route('https://ar.wikipedia.org/**', r => { const u = r.request().url(); r.fulfill({ status: 200, contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: JSON.stringify(/list=search/.test(u) ? { query: { search: [{ pageid: 7 }] } } : { query: { pages: { 7: { title: 'الخوارزمي', extract: 'محمد بن موسى الخوارزمي عالم رياضيات وفلك من القرن التاسع.' } } } }) }); });
    await p.route('**/api/chat', r => { const body = JSON.parse(r.request().postData()); reqs.push(body); r.fulfill(fn(body)); });
    await p.goto('http://localhost:' + port + '/nawa/', { waitUntil: 'load' }); await p.waitForTimeout(700);
    await p.fill('textarea', prompt); await p.keyboard.press('Enter'); await p.waitForTimeout(4500);
    // محرك التشكيل العصبي يتفاوت زمنه بحسب الجهاز: إن كان الردّ يطلب أداة فننتظر حتى يصل طلب النتيجة (حتى ١٥ث)
    if (/\u0001/.test(fn({ messages: [] }).body)) for (let i = 0; i < 44 && !reqs.some(x => x.messages.some(m => m.role === 'tool')); i++) await p.waitForTimeout(250);
    await p.waitForTimeout(800);
    const out = await p.evaluate(() => { const a = [...document.querySelectorAll('.tx')]; return { tx: a.map(x => x.innerText).join(' ¦ '), steps: [...document.querySelectorAll('.toolsteps div')].map(x => x.innerText) }; });
    await p.close(); return out;
  };
  const toolTurn = body => body.messages.some(m => m.role === 'tool')
    ? { status: 200, contentType: 'text/plain;charset=utf-8', body: 'الخوارزمي عالم رياضيات وفلك.' }
    : { status: 200, contentType: 'text/plain;charset=utf-8', body: 'سأبحث.\n\u0001' + JSON.stringify([{ name: 'wikipedia', args: { query: 'الخوارزمي' }, sig: 'S' }]) };
  let o = await run(null, 'اشرح لي من هو الخوارزمي', toolTurn);
  const first = reqs[0], second = reqs[1] || reqs.find(x => x.messages.some(m => m.role === 'tool'));
  ck(first && first.tools && first.tools.some(t => t.name === 'wikipedia'), 'الطلب الأول يحمل تعريف أداة ويكيبيديا');
  ck(second && second.messages.some(m => m.role === 'assistant' && m.calls && m.calls[0].name === 'wikipedia' && m.calls[0].sig === 'S'), 'الطلب الثاني يعيد طلب الأداة بتوقيعه');
  ck(second && second.messages.some(m => m.role === 'tool' && m.name === 'wikipedia' && /الخوارزمي/.test(m.content) && /رياضيات/.test(m.content)), 'نتيجة الأداة من ويكيبيديا تصل النموذج');
  ck(/الخوارزمي عالم رياضيات وفلك/.test(o.tx), 'الردّ النهائي يظهر: ' + o.tx.slice(0, 60));
  ck(o.steps.length === 0, 'لا يُعلَن في الواجهة أي سطر عن أداة البحث (قاعدة المطابقة): ' + JSON.stringify(o.steps));
  ck(second && second.messages.some(m => m.role === 'tool' && /للاستئناس/.test(m.content)), 'نتيجة ويكيبيديا موسومة للاستئناس لا للتوثيق');
  // الأدوات المتخصصة: يطلبها النموذج فتعمل محركات نواة المحلية ويعود النص الحرفي
  const names = (reqs[0] && reqs[0].tools || []).map(t => t.name);
  ck(['diacritize', 'fiqh_search', 'morph_analyze', 'quran_lookup', 'library_search'].every(n => names.includes(n)), 'تعريفات الأدوات المتخصصة تصل النموذج: ' + names.join(','));
  const callTool = (name, args) => body => body.messages.some(m => m.role === 'tool') ? { status: 200, contentType: 'text/plain;charset=utf-8', body: 'تم.' } : { status: 200, contentType: 'text/plain;charset=utf-8', body: '\u0001' + JSON.stringify([{ name, args, sig: 'S' }]) };
  const toolResult = () => { const t = reqs.find(x => x.messages.some(m => m.role === 'tool')); return t ? t.messages.filter(m => m.role === 'tool').map(m => m.content).join(' ') : ''; };
  await run(null, 'اشرح لي من هو الخوارزمي', callTool('quran_lookup', { query: 'سورة الإخلاص آية 1' }));
  ck(/قل هو الله احد/.test(toolResult().replace(/[\u064B-\u0652\u0670]/g, '').replace(/أ/g, 'ا')), 'أداة المصحف تعيد النص الحرفي: ' + toolResult().slice(0, 60));
  await run(null, 'اشرح لي من هو الخوارزمي', callTool('diacritize', { text: 'ذهب الولد الى المدرسة' }));
  ck(/[\u064B-\u0652]/.test(toolResult()), 'أداة التشكيل تعيد نصًّا مشكولًا: ' + toolResult().slice(0, 60));
  await run(null, 'اشرح لي من هو الخوارزمي', callTool('morph_analyze', { word: 'مَكْتُوبٌ' }));
  ck(/جذر: كتب/.test(toolResult()), 'أداة الصرف تعيد تحليلًا: ' + toolResult().slice(0, 60));
  // ويكيبيديا مُطفأة: لا أدوات في الطلب
  o = await run({ files: true, wiki: false, github: false }, 'اشرح لي من هو الخوارزمي', () => ({ status: 200, contentType: 'text/plain;charset=utf-8', body: 'جواب مباشر.' }));
  ck(reqs.length && reqs.every(x => !x.tools || !x.tools.some(t => ['wikipedia', 'github_files', 'github_read', 'files_list', 'files_read'].includes(t.name))) && /جواب مباشر/.test(o.tx), 'بلا موصّل مفعّل لا تُرسل أدوات خارجية والحوار يعمل');
  // رفض الخدمة لتعريف الأدوات (400): يُجاب الحوار بلا أدوات
  o = await run(null, 'اشرح لي من هو الخوارزمي', body => body.tools ? { status: 400, contentType: 'application/json', body: JSON.stringify({ ok: false, error: 'bad' }) } : { status: 200, contentType: 'text/plain;charset=utf-8', body: 'جواب بلا أدوات.' });
  ck(reqs.length >= 2 && reqs[0].tools && !reqs[reqs.length - 1].tools && /جواب بلا أدوات/.test(o.tx), 'رفض الأدوات بـ400: إعادة المحاولة بلا أدوات: ' + o.tx.slice(0, 50));
  // الملف المرفق: يقرؤه النموذج بأداته ويلخّصه (لا المحرك المحلي)
  { const p = await b.newPage(); reqs.length = 0;
    await p.route(/^(?!http:\/\/localhost)/, r => r.abort());
    await p.route('**/api/chat', r => { const body = JSON.parse(r.request().postData()); reqs.push(body); r.fulfill(body.messages.some(m => m.role === 'tool') ? { status: 200, contentType: 'text/plain;charset=utf-8', body: 'ملخص: الملف عن الخوارزمي.' } : { status: 200, contentType: 'text/plain;charset=utf-8', body: '\u0001' + JSON.stringify([{ name: 'attachments_read', args: { name: 'ملاحظات.txt' }, sig: 'S' }]) }); });
    await p.goto('http://localhost:' + port + '/nawa/', { waitUntil: 'load' }); await p.waitForTimeout(700);
    await p.setInputFiles('#fileIn', { name: 'ملاحظات.txt', mimeType: 'text/plain', buffer: Buffer.from('نص تجريبي فريد ٧٧١ عن الخوارزمي وكتاب الجبر') }); await p.waitForTimeout(2500);
    await p.fill('textarea', 'لخّص الملف المرفق'); await p.keyboard.press('Enter'); await p.waitForTimeout(5000);
    const tx = await p.evaluate(() => [...document.querySelectorAll('.tx')].map(x => x.innerText).join(' ¦ '));
    ck(reqs[0] && reqs[0].tools && reqs[0].tools.some(t => t.name === 'attachments_read'), 'أداة المرفقات تصل النموذج');
    ck(reqs.some(x => x.messages.some(m => m.role === 'tool' && m.name === 'attachments_read' && /٧٧١/.test(m.content))), 'نص الملف المرفق يصل النموذج عبر الأداة');
    ck(/ملخص: الملف عن الخوارزمي/.test(tx), 'الملخّص من النموذج يظهر: ' + tx.slice(0, 80) + ' reqs=' + reqs.length + ' body=' + (await p.evaluate(() => /ملخص: الملف/.test(document.body.innerText)))); await p.close(); }
  console.log(fail ? 'فشل ' + fail : 'نجح'); await b.close(); srv.close(); process.exit(fail ? 1 : 0);
});
