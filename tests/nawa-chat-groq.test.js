// مزوّد Groq: تحويل الرسائل والأدوات، التناوب مع جيميناي، تثبيت المزوّد في دورة الأدوات، وعدم تسرّب المفتاح.
process.env.GEMINI_API_KEY = "AIzaTESTKEY"; process.env.GROQ_API_KEY = "gsk_TESTSECRET123";
const h = require("../api/chat.js"); let f = 0; const ck = (c, m) => { if (!c) { f++; console.log("✗", m); } };
const R = () => { const r = { code: 0, hd: {}, out: "", status(c) { r.code = c; return r; }, setHeader(k, v) { r.hd[k] = v; }, json(o) { r.out = JSON.stringify(o); return r; }, write(t) { r.out += t; }, end() {} }; return r; };
const sseG = t => ({ ok: true, status: 200, body: (async function* () { yield Buffer.from("data: " + JSON.stringify({ candidates: [{ content: { parts: [{ text: t }] } }] }) + "\n\n"); })() });
const sseQ = (t, calls) => ({ ok: true, status: 200, body: (async function* () {
  if (t) yield Buffer.from("data: " + JSON.stringify({ choices: [{ delta: { content: t } }] }) + "\n\n");
  if (calls) { yield Buffer.from("data: " + JSON.stringify({ choices: [{ delta: { tool_calls: [{ index: 0, id: "c1", function: { name: calls, arguments: '{"que' } }] } }] }) + "\n\n"); yield Buffer.from("data: " + JSON.stringify({ choices: [{ delta: { tool_calls: [{ index: 0, function: { arguments: 'ry":"x"}' } }] } }] }) + "\n\n"); }
  yield Buffer.from("data: [DONE]\n\n"); })() });
const msgs = [{ role: "system", content: "س" }, { role: "user", content: "مرحبا" }];
(async () => {
  // تحويل الرسائل والأدوات إلى صيغة OpenAI
  const q = h.toGroq([{ role: "system", content: "س" }, { role: "user", content: "أ" },
    { role: "assistant", content: "", calls: [{ name: "wikipedia", args: { query: "ب" } }] }, { role: "tool", name: "wikipedia", content: "نتيجة" }],
    { tools: [{ name: "wikipedia", description: "د", parameters: { type: "OBJECT", properties: { query: { type: "STRING" } } } }] });
  ck(q.messages[2].tool_calls[0].function.arguments === '{"query":"ب"}' && q.messages[3].role === "tool" && q.messages[3].tool_call_id === q.messages[2].tool_calls[0].id, "ربط نتيجة الأداة بمعرّف الطلب");
  ck(q.tools[0].function.parameters.type === "object" && q.tools[0].function.parameters.properties.query.type === "string", "أنواع المخطط تُحوَّل إلى أحرف صغيرة");
  // التناوب: أربعة طلبات متتالية تصل كل مزوّد مرتين
  const hits = { g: 0, q: 0 };
  const fx = async (u, o) => { if (/groq/.test(u)) { hits.q++; return sseQ("ردّ-Groq"); } hits.g++; return sseG("ردّ-Gemini"); };
  let outs = []; for (let i = 0; i < 4; i++) { const r = R(); await h({ method: "POST", headers: { "x-forwarded-for": "10.0.0." + i }, body: { messages: msgs } }, r, fx); outs.push(r.out); }
  ck(hits.g === 2 && hits.q === 2, "تناوب بين المزوّدين (" + hits.g + "/" + hits.q + ")");
  ck(outs.every(o => /ردّ-/.test(o)), "الردّ يصل من أي مزوّد");
  // نماذج Groq المجانية الحالية (gpt-oss): جهد استدلال منخفض بلا بثّ التفكير
  let sent = null; await h({ method: "POST", headers: { "x-forwarded-for": "10.0.0.99" }, body: { messages: msgs } }, R(), async (u, o) => { if (/groq/.test(u)) { sent = JSON.parse(o.body); return sseQ("ok"); } return { ok: false, status: 503, text: async () => "x" }; });
  ck(sent && /^openai\/gpt-oss/.test(sent.model) && sent.reasoning_effort === "low" && sent.include_reasoning === false, "طلب Groq: نموذج gpt-oss بجهد منخفض بلا تفكير مبثوث (" + (sent && sent.model) + ")");
  // سقوط أحد المزوّدين: ينتقل الطلب إلى الآخر
  let r = R(); await h({ method: "POST", headers: { "x-forwarded-for": "10.0.1.1" }, body: { messages: msgs } }, r, async u => /groq/.test(u) ? { ok: false, status: 429, text: async () => "quota gsk_TESTSECRET123" } : sseG("من-جيميناي"));
  ck(/من-جيميناي/.test(r.out), "رفض Groq بحصة: ينتقل إلى جيميناي");
  r = R(); await h({ method: "POST", headers: { "x-forwarded-for": "10.0.1.2" }, body: { messages: msgs } }, r, async u => /groq/.test(u) ? sseQ("من-Groq") : { ok: false, status: 503, text: async () => "overload" });
  ck(/من-Groq/.test(r.out), "فشل جيميناي: ينتقل إلى Groq");
  // طلب أداة من Groq يعود بصيغة الفاصل نفسها بلا توقيع
  r = R(); await h({ method: "POST", headers: { "x-forwarded-for": "10.0.1.3" }, body: { messages: msgs, tools: [{ name: "wikipedia", description: "د", parameters: { type: "object", properties: { query: { type: "string" } } } }] } }, r, async u => /groq/.test(u) ? sseQ("", "wikipedia") : { ok: false, status: 503, text: async () => "x" });
  const m = /\u0001(.*)$/s.exec(r.out); const calls = m && JSON.parse(m[1]);
  ck(calls && calls[0].name === "wikipedia" && calls[0].args.query === "x" && !calls[0].sig, "طلب أداة من Groq: يُجمَّع من أجزاء البث");
  // دورة الأدوات تُثبَّت على المزوّد الذي أنتجها: بلا توقيع ← Groq، بتوقيع ← جيميناي
  const seen = []; const fy = async u => { seen.push(/groq/.test(u) ? "q" : "g"); return /groq/.test(u) ? sseQ("ok") : sseG("ok"); };
  const turn = sig => [{ role: "user", content: "أ" }, { role: "assistant", content: "", calls: [{ name: "wikipedia", args: {}, sig }] }, { role: "tool", name: "wikipedia", content: "ن" }];
  for (let i = 0; i < 3; i++) { await h({ method: "POST", headers: { "x-forwarded-for": "10.0.2." + i }, body: { messages: turn(undefined) } }, R(), fy); }
  ck(seen.length === 3 && seen.every(x => x === "q"), "سجلّ أدوات بلا توقيع: Groq فقط (" + seen.join("") + ")");
  seen.length = 0;
  for (let i = 0; i < 3; i++) { await h({ method: "POST", headers: { "x-forwarded-for": "10.0.3." + i }, body: { messages: turn("SIG") } }, R(), fy); }
  ck(seen.length === 3 && seen.every(x => x === "g"), "سجلّ أدوات بتوقيع: جيميناي فقط (" + seen.join("") + ")");
  // لا تسرّب للمفتاح في الأخطاء
  r = R(); await h({ method: "POST", headers: { "x-forwarded-for": "10.0.4.1" }, body: { messages: msgs } }, r, async u => ({ ok: false, status: 500, text: async () => "bad key gsk_TESTSECRET123 AIzaTESTKEY" }));
  ck(!/gsk_TESTSECRET123/.test(r.out), "مفتاح Groq لا يظهر في ردّ الخطأ: " + r.out.slice(0, 160));
  // فحص الصحة يبيّن المزوّدين
  r = R(); await h({ method: "GET", url: "/api/chat?check=1", headers: {} }, r, async u => /groq/.test(u) ? sseQ("تم") : { ok: false, status: 503, text: async () => "x" });
  const c = JSON.parse(r.out); ck(c.ok && c.groq.ok && !c.gemini.ok && c.gkeys === 1, "فحص الصحة: مزوّد سليم يكفي ويُبلَّغ عن كل مزوّد");
  console.log(f ? "فشل " + f : "نجح"); process.exit(f ? 1 : 0);
})();
