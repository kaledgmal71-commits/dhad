// يقيس ثبات سلسلة التوليد على الموقع الحي: ١٢ رسالة قصيرة متتابعة من واجهة نواة، ويسجّل لكل رسالة زمنها وحالة كل طلب /api/chat وسبب الفشل إن وُجد (error وwhy من الوسيط).
const { chromium, devices } = require('playwright');
const BASE = process.env.BASE || 'https://dhad-lang-beta.vercel.app';
const Q = ['مساء الخير', 'السلام عليكم', 'كيف حالك اليوم؟', 'صباح النور', 'اشرح لي معنى الصبر في جملة واحدة', 'ما عاصمة مصر؟', 'أهلا', 'اكتب جملة عن الربيع', 'شكرا لك', 'ما لون السماء؟', 'مرحبا بك', 'كم يساوي ٧ × ٨؟'];
(async () => {
  const b = await chromium.launch(); const ctx = await b.newContext({ ...devices['Pixel 7'], locale: 'ar-EG', timezoneId: 'Africa/Cairo' }); const p = await ctx.newPage();
  let ev = [];
  p.on('response', async r => { if (/\/api\/chat/.test(r.url()) && r.request().method() === 'POST') { let t = ''; try { t = (await r.text()).slice(0, 200).replace(/\s+/g, ' '); } catch (e) {} ev.push(r.status() + ' ' + (r.status() === 200 ? '' : t)); } });
  await p.goto(BASE + '/nawa/', { waitUntil: 'load' }); await p.waitForTimeout(1500);
  let i = 0, bad = 0;
  for (const q of Q) {
    i++; ev = []; const t0 = Date.now();
    await p.fill('#in', q); await p.keyboard.press('Enter');
    try { await p.waitForFunction((n) => { const a = document.querySelectorAll('.msg.a'); if (a.length < n) return false; const l = a[a.length - 1]; return l.querySelector('.acts') || /تعذّر|فشل/.test(l.innerText); }, i, { timeout: 70000 }); } catch (e) { ev.push('timeout'); }
    await p.waitForTimeout(500);
    const ans = await p.evaluate(() => { const a = document.querySelectorAll('.msg.a'); const l = a[a.length - 1]; return l ? l.innerText.replace(/\n+/g, ' ').slice(0, 90) : ''; });
    const failed = /تعذّر إكمال/.test(ans); if (failed) bad++;
    console.log(JSON.stringify({ i, q, ms: Date.now() - t0, failed, calls: ev, ans }));
    await p.waitForTimeout(3000);
  }
  console.log('SUMMARY failed', bad, 'of', Q.length);
  await b.close();
})();
