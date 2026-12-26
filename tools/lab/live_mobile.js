// يعيد على الموقع الحي ما يفعله زائر بهاتف Chrome: تحية ثم طلب تخريج ثم صياغة ثانية في جلسة واحدة، ويسجّل كل ما يكشف سبب «تعذّر إكمال الرد»: أخطاء الصفحة والكونسول والطلبات الفاشلة وردود /api/chat وتفصيل خطة الرد.
const { chromium, devices } = require('playwright'); const fs = require('fs');
const BASE = process.env.BASE || 'https://dhad-lang-beta.vercel.app'; const OUT = process.env.OUT || 'e2e-out'; fs.mkdirSync(OUT, { recursive: true });
const Q = ['مساء الخير', 'قم بتخريج حديث ابن عمر بني الإسلام على خمس', 'حديث بني الإسلام على خمس'];
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ ...devices['Pixel 7'], locale: 'ar-EG', timezoneId: 'Africa/Cairo' }); const p = await ctx.newPage();
  const ev = [];
  p.on('console', m => { if (/error|warn/i.test(m.type())) ev.push('console.' + m.type() + ': ' + m.text().slice(0, 300)); });
  p.on('pageerror', e => ev.push('pageerror: ' + String(e && e.message).slice(0, 300)));
  p.on('requestfailed', r => ev.push('requestfailed: ' + r.method() + ' ' + r.url().slice(0, 120) + ' ' + (r.failure() && r.failure().errorText)));
  p.on('response', async r => { const u = r.url(); if (/\/api\//.test(u)) { let t = ''; try { t = (await r.text()).slice(0, 220).replace(/\s+/g, ' '); } catch (e) {} ev.push('resp ' + r.request().method() + ' ' + u.replace(BASE, '') + ' ' + r.status() + ' ' + t); } });
  await p.goto(BASE + '/nawa/', { waitUntil: 'load' }); await p.waitForTimeout(1500);
  let i = 0;
  for (const q of Q) {
    i++; ev.length = 0; const t0 = Date.now();
    await p.fill('#in', q); await p.keyboard.press('Enter');
    try { await p.waitForFunction((n) => { const a = document.querySelectorAll('.msg.a'); if (a.length < n) return false; const l = a[a.length - 1]; return l.querySelector('.acts') || /تعذّر|فشل/.test(l.innerText); }, i, { timeout: 70000 }); } catch (e) { ev.push('timeout'); }
    await p.waitForTimeout(800);
    const ans = await p.evaluate(() => { const a = document.querySelectorAll('.msg.a'); const l = a[a.length - 1]; return l ? l.innerText.replace(/\n{2,}/g, '\n').slice(0, 900) : ''; });
    console.log(JSON.stringify({ i, q, ms: Date.now() - t0, ans, ev: ev.slice(0, 14) }));
    await p.screenshot({ path: OUT + '/m' + i + '.png' });
  }
  const ls = await p.evaluate(() => { const o = {}; try { for (let k = 0; k < localStorage.length; k++) { const key = localStorage.key(k); o[key] = String(localStorage.getItem(key)).slice(0, 120); } } catch (e) {} return o; });
  console.log('LS', JSON.stringify(ls));
  await b.close();
})();
