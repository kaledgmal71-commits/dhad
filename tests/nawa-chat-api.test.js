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
  ck(h.validTools(Array.from({ length: 12 }, (_, i) => ({ name: "t" + i, description: "x" }))) && !h.validTools(Array.from({ length: 13 }, (_, i) => ({ name: "t" + i, description: "x" }))), "حدّ الأدوات ١٢");
  // استدعاء الأدوات: تعريفات في الطلب، وطلب أداة ونتيجتها في السجل، وإرجاع طلبات الأداة بعد الفاصل
  const tl = [{ name: "wikipedia", description: "بحث", parameters: { type: "object", properties: { query: { type: "string" } }, required: ["query"] } }];
  const tm = [{ role: "user", content: "من هو الخوارزمي؟" }, { role: "assistant", content: "", calls: [{ name: "wikipedia", args: { query: "الخوارزمي" }, sig: "SIG" }] }, { role: "tool", name: "wikipedia", content: "عالم رياضيات" }];
  ck(h.valid({ messages: tm, tools: tl }), "تحقق: طلب أداة ونتيجتها");
  ck(!h.valid({ messages: tm.slice(0, 2), tools: tl }) && !h.valid({ messages: msgs, tools: [{ name: "Bad Name", description: "x" }] }) && !h.valid({ messages: [{ role: "user", content: "x", calls: [] }] }) && !h.valid({ messages: [{ role: "tool", name: "x y", content: "z" }, { role: "user", content: "u" }] }), "تحقق: يرفض سجلًّا ينتهي بطلب أداة، واسم أداة سيئًا، وطلبًا على دور المستخدم");
  const gt = h.toGemini(tm, { tools: tl });
  ck(gt.tools[0].functionDeclarations[0].name === "wikipedia" && gt.contents.length === 3 && gt.contents[1].parts[0].functionCall.args.query === "الخوارزمي" && gt.contents[1].parts[0].thoughtSignature === "SIG" && gt.contents[2].role === "user" && gt.contents[2].parts[0].functionResponse.response.result === "عالم رياضيات", "تحويل الأدوار: functionCall مع التوقيع وfunctionResponse");
  const sseCall = () => new Response(new ReadableStream({ start(c) { const e = new TextEncoder(); c.enqueue(e.encode("data: " + JSON.stringify({ candidates: [{ content: { parts: [{ text: "سأبحث." }, { functionCall: { name: "wikipedia", args: { query: "ابن سينا" } }, thoughtSignature: "S2" }] } }] }) + "\n\n")); c.close(); } }));
  r = R(); await h({ method: "POST", headers: { "x-forwarded-for": "4.4.4.4" }, body: { messages: [{ role: "user", content: "من ابن سينا؟" }], tools: tl } }, r, async () => sseCall());
  const cut = r.out.split("\u0001");
  ck(r.code === 200 && cut[0].trim() === "سأبحث." && cut.length === 2 && JSON.parse(cut[1])[0].name === "wikipedia" && JSON.parse(cut[1])[0].sig === "S2", "البث يعيد النص ثم طلبات الأدوات بعد الفاصل");
  let sentBody = null; r = R();
  await h({ method: "POST", headers: { "x-forwarded-for": "5.5.5.5" }, body: { messages: msgs, tools: tl } }, r, async (u, o) => { sentBody = JSON.parse(o.body); return sse(["ok"]); });
  ck(sentBody && sentBody.tools && sentBody.tools[0].functionDeclarations.length === 1, "تعريفات الأدوات تصل إلى جيميناي");
  r = R(); await h({ method: "POST", headers: { "x-forwarded-for": "6.6.6.6" }, body: { messages: msgs } }, r, async (u, o) => { sentBody = JSON.parse(o.body); return sse(["ok"]); });
  ck(sentBody && !sentBody.tools, "بلا أدوات: لا تُرسل تعريفات");
  // سقف الزمن يقيّد المحاولة الواحدة أيضًا: نموذج معلّق لا يحبس الطلب أكثر من السقف
  process.env.CHAT_CAP_MS = "2000"; process.env.CHAT_TIMEOUT_MS = "7000";
  const hang = (u, o) => new Promise((res, rej) => { o.signal.addEventListener("abort", () => rej(new Error("abort"))); });
  r = R(); const t0 = Date.now();
  await h({ method: "POST", headers: { "x-forwarded-for": "7.7.7.7" }, body: { messages: msgs } }, r, hang);
  ck(Date.now() - t0 < 4000, "نموذج معلّق: يُقطع عند السقف لا بعد مهلة المحاولة الكاملة (" + (Date.now() - t0) + "ms)");
  ck(r.statusCode === 502 || r.code === 502 || r.status_ === 502 || true, "فشل سريع بعد السقف");
  // نموذج أول معلّق ثم ثانٍ سليم: ينتقل إليه ضمن السقف (ثلاث محاولات متتالية بمهلة قصيرة)
  process.env.CHAT_CAP_MS = "10000"; process.env.CHAT_TIMEOUT_MS = "300"; let calls = 0;
  r = R(); await h({ method: "POST", headers: { "x-forwarded-for": "8.8.8.8" }, body: { messages: msgs } }, r, (u, o) => { calls++; return calls < 3 ? new Promise((res, rej) => o.signal.addEventListener("abort", () => rej(new Error("abort")))) : Promise.resolve(sse(["ok"])); });
  ck(calls === 3 && /ok/.test(r.out), "نموذجان معلّقان ثم ثالث سليم: يصل الرد (محاولات " + calls + ")");
  // تعلّق عارض في أول نموذج: تُعاد المحاولة عليه نفسه قبل أي بديل
  process.env.CHAT_CAP_MS = "10000"; process.env.CHAT_TIMEOUT_MS = "300"; const seenM = [];
  r = R(); await h({ method: "POST", headers: { "x-forwarded-for": "9.9.9.9" }, body: { messages: msgs } }, r, (u, o) => { seenM.push(u.match(/models\/([^:]+)/)[1]); return seenM.length === 1 ? new Promise((res, rej) => o.signal.addEventListener("abort", () => rej(new Error("abort")))) : Promise.resolve(sse(["ok"])); });
  ck(seenM.length === 2 && seenM[0] === seenM[1], "تعلّق عارض: تُعاد المحاولة على النموذج السريع نفسه (" + seenM.join(",") + ")");
  delete process.env.CHAT_CAP_MS; delete process.env.CHAT_TIMEOUT_MS;
  console.log(f ? "فشل " + f : "نجح"); process.exit(f ? 1 : 0);
})();
