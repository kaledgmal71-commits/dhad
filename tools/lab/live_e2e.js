// اختبار طرفي حقيقي على الموقع الحي بمتصفح كامل ومقاس هاتف: يكتب كما يكتب المستخدم ويسجّل حمولة /api/chat الفعلية وردّها وما يظهر في الشاشة.
const { chromium, devices } = require('playwright');
const fs = require('fs');
const BASE = process.env.BASE || 'https://dhad-lang-beta.vercel.app';
const OUT = process.env.OUT || 'e2e-out'; fs.mkdirSync(OUT, { recursive: true });
const FRESH = ['مرحبا', 'عرف نفسك', 'اشرح لي الفرق بين الفاعل والمفعول به في جملتين', 'شكّل: ذهب الولد إلى المدرسة', 'مرحبا', 'مرحبا'];
const CONV = ['مرحبا', 'ما اسمك؟', 'لخّص لي كلامك السابق في سطر', 'اكتب لي جملة عن العلم'];
let ok = 0, fail = 0, n = 0;
async function turn(page, q, tag) {
  const calls = [];
  const onResp = async r => {
    if (!/\/api\/chat/.test(r.url()) || r.request().method() !== 'POST') return;
    let pd = {}; try { pd = JSON.parse(r.request().postData() || '{}'); } catch (e) {}
    let txt = ''; try { txt = (await r.text()).slice(0, 140); } catch (e) { txt = 'EXC ' + e.message; }
    calls.push({ status: r.status(), msgs: (pd.messages || []).length, tools: (pd.tools || []).length, tier: pd.tier, bytes: (r.request().postData() || '').length, head: txt, t: Date.now() - t0 });
  };
  page.on('response', onResp);
  const t0 = Date.now();
  await page.fill('#in', q); await page.keyboard.press('Enter');
  let done = false;
  try { await page.waitForFunction(() => { const a = document.querySelectorAll('.msg.a'); const l = a[a.length - 1]; return l && (l.querySelector('.acts') || /تعذّر|فشل/.test(l.innerText)); }, null, { timeout: 70000 }); done = true; } catch (e) {}
  await page.waitForTimeout(400);
  const ans = await page.evaluate(() => { const a = document.querySelectorAll('.msg.a'); const l = a[a.length - 1]; return l ? l.innerText.replace(/\s+/g, ' ').slice(0, 200) : ''; });
  page.off('response', onResp);
  const bad = !done || /تعذّر إكمال|فشل الطلب|تعذّر/.test(ans) || !ans.trim();
  bad ? fail++ : ok++; n++;
  console.log(JSON.stringify({ tag, q, ms: Date.now() - t0, bad, ans, calls }), flush());
  await page.screenshot({ path: `${OUT}/${String(n).padStart(2, '0')}-${tag}.png` });
}
function flush() { return undefined; }
(async () => {
  const b = await chromium.launch();
  for (const q of FRESH) {   // جلسة نظيفة لكل سؤال: أول رسالة في محادثة جديدة
    const ctx = await b.newContext({ ...devices['Pixel 7'], locale: 'ar-EG', timezoneId: 'Africa/Cairo' }); const p = await ctx.newPage();
    await p.goto(BASE + '/nawa/', { waitUntil: 'load' }); await p.waitForTimeout(1200);
    await turn(p, q, 'fresh'); await ctx.close();
  }
  const ctx = await b.newContext({ ...devices['Pixel 7'], locale: 'ar-EG', timezoneId: 'Africa/Cairo' }); const p = await ctx.newPage();
  await p.goto(BASE + '/nawa/', { waitUntil: 'load' }); await p.waitForTimeout(1200);
  for (const q of CONV) await turn(p, q, 'conv');
  await b.close();
  console.log('الخلاصة: نجح', ok, 'من', n, '| فشل', fail);
  process.exit(0);
})().catch(e => { console.log('EXC', e.message); process.exit(1); });
