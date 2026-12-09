// وسيط الدردشة: التحويل إلى صيغة جيميناي، التحقق من المدخلات، سلسلة التحويل عند نفاد الحصة، البث، وعدم تسريب المفتاح.
const h = require("../api/chat.js"); let f = 0;
const ck = (c, m) => { if (!c) { f++; console.log("✗", m); } };
const R = () => { const r = { code: 0, hd: {}, out: "", status(c) { r.code = c; return r; }, setHeader(k, v) { r.hd[k] = v; }, json(o) { r.out = JSON.stringify(o); return r; }, write(t) { r.out += t; }, end() { r.ended = true; } }; return r; };
const sse = parts => new Response(new ReadableStream({ start(c) { const e = new TextEncoder(); for (const p of parts) c.enqueue(e.encode("data: " + JSON.stringify({ candidates: [{ content: { parts: [{ text: p }] } }] }) + "\n\n")); c.close(); } }));
const msgs = [{ role: "system", content: "س" }, { role: "user", content: "مرحبا" }, { role: "assistant", content: "أهلا" }, { role: "user", content: "كيف؟" }];
(async () => {
  const g = h.toGemini(msgs);
  ck(g.systemInstruction.parts[0].text === "س" && g.contents.length === 3 && g.contents[1].role === "model", "تحويل الأدوار");
  ck(h.valid({ messages: msgs }) && !h.valid({ messages: [{ role: "assistant", content: "x" }] }) && !h.valid({ messages: [{ role: "user", content: "x".repeat(30000) }] }) && !h.valid({}), "تحقق المدخلات");
  let r = R(); delete process.env.GEMINI_API_KEY; await h({ method: "POST", headers: {}, body: { messages: msgs } }, r, async () => sse(["x"]));
  ck(r.code === 503 && /nokey/.test(r.out), "بلا مفتاح: 503 nokey");
  process.env.GEMINI_API_KEY = "SECRET-KEY"; process.env.GEMINI_API_KEY_2 = "SECRET-2";
  const seen = []; r = R();
  await h({ method: "POST", headers: { "x-forwarded-for": "1.1.1.1" }, body: { messages: msgs } }, r, async (u, o) => { seen.push(u.split("models/")[1].split(":")[0] + "|" + o.headers["x-goog-api-key"]); return seen.length < 3 ? new Response("{}", { status: 429 }) : sse(["مر", "حبا"]); });
  ck(r.code === 200 && r.out === "مرحبا" && r.ended, "بث النص عبر التحويل");
  ck(seen.length === 3 && seen[0].startsWith("gemini-3.5-flash-lite|SECRET-KEY") && seen[1].endsWith("SECRET-2") && !JSON.stringify(r.hd).includes("SECRET"), "تحويل المفتاح ثم النموذج وعدم التسريب");
  r = R(); await h({ method: "POST", headers: { "x-forwarded-for": "2.2.2.2" }, body: { messages: msgs } }, r, async () => new Response("{}", { status: 429 }));
  ck(r.code === 503 && /quota/.test(r.out), "نفاد كل الحصص: 503 quota");
  let last; for (let i = 0; i < 22; i++) { last = R(); await h({ method: "POST", headers: { "x-forwarded-for": "3.3.3.3" }, body: { messages: msgs } }, last, async () => sse(["a"])); }
  ck(last.code === 429, "حدّ الدقيقة");
  r = R(); await h({ method: "GET", headers: {} }, r); ck(r.code === 405, "GET مرفوض");
  console.log(f ? "فشل " + f : "نجح"); process.exit(f ? 1 : 0);
})();
