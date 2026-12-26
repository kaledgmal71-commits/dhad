// وسيط الدردشة العامة: يستقبل سجلّ المحادثة من واجهة نواة ويبثّ ردّ نموذج توليد خارجي (جيميناي، الخطة المجانية).
// المفتاح في متغيرات البيئة فقط ولا يصل المتصفح. سلسلة تحويل تلقائي: مفاتيح متعددة × نماذج متعددة عند نفاد الحصة.
const MODELS = (process.env.CHAT_MODELS || "gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.8-flash,gemini-3.6-flash").split(",");
const MAX_CHARS = 24000, MAX_MSGS = 30, PER_MIN = 20, PER_DAY = 200;
const mins = new Map(), days = new Map();
function limited(ip) {
  const now = Date.now(), m = (mins.get(ip) || []).filter(t => now - t < 60000); m.push(now); mins.set(ip, m);
  const d = (days.get(ip) || []).filter(t => now - t < 86400000); d.push(now); days.set(ip, d);
  if (mins.size > 2000) mins.clear(); if (days.size > 2000) days.clear();
  return m.length > PER_MIN ? "minute" : d.length > PER_DAY ? "day" : null;
}
function keys() { return [process.env.GEMINI_API_KEY, process.env.GEMINI_API_KEY_2, process.env.GEMINI_API_KEY_3].filter(Boolean); }
function toGemini(messages, opt) {
  opt = opt || {};
  const sys = messages.filter(m => m.role === "system").map(m => m.content).join("\n\n");
  const contents = [];
  // يضيف جزءًا إلى آخر دور مطابق (الأجزاء النصية المتجاورة تُدمج، وطلبات الأدوات ونتائجها تبقى أجزاءً مستقلة)
  const push = (role, part) => {
    const last = contents[contents.length - 1];
    if (last && last.role === role) {
      const lp = last.parts, t = lp[lp.length - 1];
      if (part.text !== undefined && t && t.text !== undefined) t.text += "\n" + part.text; else lp.push(part);
    } else contents.push({ role, parts: [part] });
  };
  for (const m of messages) {
    if (m.role === "system") continue;
    if (m.role === "tool") { push("user", { functionResponse: { name: m.name, response: { result: m.content } } }); continue; }
    if (m.role === "assistant" && Array.isArray(m.calls) && m.calls.length) {
      if (m.content) push("model", { text: m.content });
      for (const c of m.calls) { const p = { functionCall: { name: c.name, args: c.args || {} } }; if (c.sig) p.thoughtSignature = c.sig; push("model", p); }
      continue;
    }
    push(m.role === "assistant" ? "model" : "user", { text: m.content });
  }
  while (contents.length && contents[0].role !== "user") contents.shift();
  const body = { contents, generationConfig: { temperature: opt.temperature == null ? 0.6 : opt.temperature, maxOutputTokens: opt.maxOutputTokens || 1400, thinkingConfig: { thinkingBudget: 0 } } };
  if (opt.json) body.generationConfig.responseMimeType = "application/json";
  if (opt.search) body.tools = [{ google_search: {} }];
  else if (opt.tools && opt.tools.length) body.tools = [{ functionDeclarations: opt.tools }];
  if (sys) body.systemInstruction = { parts: [{ text: sys }] };
  return body;
}
const TOOL_NAME = /^[a-z][a-z0-9_]{0,39}$/;
function validTools(t) {
  if (t === undefined) return true;
  if (!Array.isArray(t) || t.length > 12) return false;
  let n = 0;
  for (const x of t) {
    if (!x || typeof x.name !== "string" || !TOOL_NAME.test(x.name) || typeof x.description !== "string" || x.description.length > 400) return false;
    if (x.parameters !== undefined && (typeof x.parameters !== "object" || x.parameters === null)) return false;
    n += JSON.stringify(x).length;
  }
  return n <= 9000;
}
function valid(b) {
  if (!b || !Array.isArray(b.messages) || !b.messages.length || b.messages.length > MAX_MSGS || !validTools(b.tools)) return false;
  let n = 0;
  for (const m of b.messages) {
    if (!m || !["system", "user", "assistant", "tool"].includes(m.role) || typeof m.content !== "string") return false;
    if (m.role === "tool" && (typeof m.name !== "string" || !TOOL_NAME.test(m.name))) return false;
    if (m.calls !== undefined) {
      if (m.role !== "assistant" || !Array.isArray(m.calls) || m.calls.length > 4 || m.calls.some(c => !c || typeof c.name !== "string" || !TOOL_NAME.test(c.name))) return false;
      n += JSON.stringify(m.calls).length;
    }
    n += m.content.length;
  }
  const last = b.messages[b.messages.length - 1].role;
  return n <= MAX_CHARS && (last === "user" || last === "tool");
}
// ========== مزوّد Groq (احتياطي ومتبادل مع جيميناي؛ واجهة متوافقة مع OpenAI) ==========
const GROQ_MODELS = (process.env.GROQ_MODELS || "openai/gpt-oss-120b,openai/gpt-oss-20b,llama-3.3-70b-versatile,llama-3.1-8b-instant").split(",");
const GROQ_URL = "https://api.groq.com/openai/v1/chat/completions";
function gkeys() { return [process.env.GROQ_API_KEY, process.env.GROQ_API_KEY_2].filter(Boolean); }
function lc(x) { if (Array.isArray(x)) return x.map(lc); if (x && typeof x === "object") { const o = {}; for (const k of Object.keys(x)) o[k] = k === "type" && typeof x[k] === "string" ? x[k].toLowerCase() : lc(x[k]); return o; } return x; }
function toGroq(messages, opt) {
  opt = opt || {}; const out = []; let pend = [], n = 0;
  for (const m of messages) {
    if (m.role === "tool") { out.push({ role: "tool", tool_call_id: pend.shift() || "call_x" + (++n), content: m.content }); continue; }
    if (m.role === "assistant" && Array.isArray(m.calls) && m.calls.length) {
      pend = m.calls.map(() => "call_" + (++n));
      out.push({ role: "assistant", content: m.content || null, tool_calls: m.calls.map((c, i) => ({ id: pend[i], type: "function", function: { name: c.name, arguments: JSON.stringify(c.args || {}) } })) });
      continue;
    }
    out.push({ role: m.role, content: m.content });
  }
  const b = { messages: out, stream: true, temperature: opt.temperature == null ? 0.6 : opt.temperature, max_tokens: opt.maxOutputTokens || 1400 };
  if (opt.tools && opt.tools.length) b.tools = opt.tools.map(t => ({ type: "function", function: { name: t.name, description: t.description, parameters: lc(t.parameters || { type: "object", properties: {} }) } }));
  if (opt.json) b.response_format = { type: "json_object" };
  return b;
}
// المحاولات تتناوب بين المزوّدين؛ وسجلّ أدوات سابق يثبّت المزوّد الذي أنتجه (توقيع الفكر لجيميناي، ولا توقيع في Groq)
let rr = 0;
function plan(forced, hasQ, tier) {
  const M = tier === "deep" ? MODELS.slice().reverse() : MODELS, GM = tier === "deep" ? GROQ_MODELS.slice().reverse() : GROQ_MODELS; // «متعمّق»: النماذج الأكبر أولًا
  const g = keys().length ? [M[0]].concat(M).map(m => ({ p: "g", m })) : [];
  const q = hasQ && gkeys().length ? [GM[0]].concat(GM).map(m => ({ p: "q", m })) : [];
  if (forced === "g" && g.length) return g;
  if (forced === "q" && q.length) return q;
  const a = rr++ % 2 === 0 ? [g, q] : [q, g], out = [];
  for (let i = 0; i < Math.max(g.length, q.length); i++) for (const l of a) if (l[i]) out.push(l[i]);
  return out;
}
function forcedProv(messages) {
  let f = null;
  for (const m of messages || []) if (m.role === "assistant" && Array.isArray(m.calls) && m.calls.length) f = m.calls.some(c => c.sig) ? "g" : "q";
  return f;
}
// يجرّب المحاولات بالتناوب حتى ينجح الاتصال؛ يعيد استجابة البث مع اسم المزوّد أو سبب الفشل
async function open(body, fetchFn, tmo, qbody, forced, tier) {
  const gk = keys(), qk = qbody ? gkeys() : [];
  if (!gk.length && !qk.length) return { err: "nokey" };
  let last = "quota", why = [];
  const per = tmo ? 20000 : tier === "deep" ? 9000 : (+process.env.CHAT_TIMEOUT_MS || 3500);
  async function once(ep, b, ms) {
    const ac = new AbortController(), tm = setTimeout(() => ac.abort(), ms);
    try { return await fetchFn(ep.u, { method: "POST", signal: ac.signal, headers: Object.assign({ "content-type": "application/json" }, ep.h), body: JSON.stringify(b) }); } catch (e) { return null; } finally { clearTimeout(tm); }
  }
  // سقف زمني للمحاولات كلها: بعده يعيد الوسيط الفشل سريعًا ليعيد المتصفح المحاولة بدل أن ينتظر الزائر نصف دقيقة
  const t0 = Date.now(), CAP = tmo ? 60000 : tier === "deep" ? 22000 : (+process.env.CHAT_CAP_MS || 10000);
  for (const a of plan(forced, !!qbody, tier)) for (const k of (a.p === "g" ? gk : qk)) {
    const rem = CAP - (Date.now() - t0);
    if (rem < 1500) { why.push("سقف الزمن"); return { err: last, why: why.slice(0, 6) }; }
    const ep = a.p === "g" ? { u: "https://generativelanguage.googleapis.com/v1beta/models/" + a.m + ":streamGenerateContent?alt=sse", h: { "x-goog-api-key": k } } : { u: GROQ_URL, h: { authorization: "Bearer " + k } };
    const pay = a.p === "g" ? body : Object.assign({}, qbody, { model: a.m }, /^openai\/gpt-oss/.test(a.m) ? { reasoning_effort: "low", include_reasoning: false } : {}); // نماذج الاستدلال: جهد منخفض بلا بثّ التفكير ليصل الجواب سريعًا
    let r = await once(ep, pay, Math.min(per, rem));
    // بعض النماذج الخفيفة ترفض thinkingConfig (400): تُعاد المحاولة مرة بدونه قبل الانتقال إلى التالي
    if (a.p === "g" && r && r.status === 400 && body.generationConfig && body.generationConfig.thinkingConfig) {
      try { why.push(a.m.slice(-8) + " 400→بلا thinking"); await r.text(); } catch (e) { /* */ }
      const g = Object.assign({}, body.generationConfig); delete g.thinkingConfig;
      r = await once(ep, Object.assign({}, body, { generationConfig: g }), Math.min(per, Math.max(1500, CAP - (Date.now() - t0))));
    }
    if (!r) { last = "net"; continue; }
    if (r.ok && r.body) return { r, prov: a.p, model: a.m };
    last = r.status === 429 ? "quota" : "upstream";
    try { why.push(a.p + ":" + a.m.slice(-8) + " " + r.status + " " + String((await r.text()).replace(/AQ\.[\w-]+|AIza[\w-]+|gsk_[\w-]+/g, "***").replace(/\s+/g, " ")).slice(0, 110)); } catch (e) { why.push(String(r.status)); }
    if (r.status === 400) last = "bad"; // مرفوض لهذا النموذج: يُجرَّب التالي، ويُعاد "bad" فقط إن فشلت كلها بـ 400
  }
  return { err: last, why: why.slice(0, 6) };
}
// واجهة موحّدة: رسائل ← بثّ (للعامل الدوري وغيره)
function open2(msgs, opt, fetchFn, tmo) { opt = opt || {}; return open(toGemini(msgs, opt), fetchFn, tmo, opt.search ? null : toGroq(msgs, opt), forcedProv(msgs), opt.tier); }
// يقرأ البث من أي مزوّد: يمرّر النص إلى onText ويعيد طلبات الأدوات
async function pump(o, onText) {
  const dec = new TextDecoder(); let buf = ""; const calls = [], acc = {};
  try {
    for await (const chunk of o.r.body) {
      buf += dec.decode(chunk, { stream: true });
      let i; while ((i = buf.indexOf("\n")) >= 0) {
        const line = buf.slice(0, i).trim(); buf = buf.slice(i + 1);
        if (!line.startsWith("data:")) continue;
        const d = line.slice(5).trim(); if (d === "[DONE]") continue;
        let j; try { j = JSON.parse(d); } catch (e) { continue; }
        if (o.prov === "q") {
          const dl = ((j.choices || [])[0] || {}).delta || {};
          if (dl.content) onText(dl.content);
          for (const tc of dl.tool_calls || []) { const a = acc[tc.index || 0] || (acc[tc.index || 0] = { name: "", args: "" }); if (tc.function) { if (tc.function.name) a.name = tc.function.name; if (tc.function.arguments) a.args += tc.function.arguments; } }
        } else {
          const t = (((j.candidates || [])[0] || {}).content || {}).parts;
          if (t) for (const p of t) { if (p.text) onText(p.text); else if (p.functionCall && calls.length < 4) calls.push({ name: p.functionCall.name, args: p.functionCall.args || {}, sig: p.thoughtSignature }); }
        }
      }
    }
  } catch (e) { /* انقطع البث: يُنهى بما وصل */ }
  for (const k of Object.keys(acc)) if (calls.length < 4 && acc[k].name) { let args = {}; try { args = JSON.parse(acc[k].args || "{}"); } catch (e) { /* */ } calls.push({ name: acc[k].name, args }); }
  return calls;
}
module.exports = async (req, res, fetchFn) => {
  fetchFn = fetchFn || fetch;
  if (req.method === "GET" && /(^|[?&])check(=|&|$)/.test(String(req.url || ""))) { // فحص صحة: نداء صغير حقيقي لكل مزوّد بلا كشف للمفاتيح
    const m = [{ role: "user", content: "قل: تم" }], res2 = {};
    for (const [n, f] of [["gemini", "g"], ["groq", "q"]]) {
      const o = await open(toGemini(m), fetchFn, 0, toGroq(m), f);
      if (o.r && o.r.body && o.r.body.cancel) o.r.body.cancel().catch(() => {});
      res2[n] = { ok: !o.err, error: o.err || null, why: o.why || null };
    }
    const ok = res2.gemini.ok || res2.groq.ok;
    return res.status(ok ? 200 : 503).json({ ok, error: ok ? null : res2.gemini.error, why: res2.gemini.why, keys: keys().length, gkeys: gkeys().length, models: MODELS.length, gemini: res2.gemini, groq: res2.groq });
  }
  if (req.method === "GET" && /(^|[?&])bench(=|&|$)/.test(String(req.url || ""))) { // قياس زمن أول بايت لكل نموذج (يستهلك نداءً صغيرًا لكل نموذج)
    const out = [], k = keys()[0]; if (!k) return res.status(503).json({ ok: false, error: "nokey" });
    for (const model of MODELS) {
      const t0 = Date.now(), ac = new AbortController(), tm = setTimeout(() => ac.abort(), 25000);
      try {
        const r = await fetchFn("https://generativelanguage.googleapis.com/v1beta/models/" + model + ":streamGenerateContent?alt=sse", { method: "POST", signal: ac.signal, headers: { "content-type": "application/json", "x-goog-api-key": k }, body: JSON.stringify(toGemini([{ role: "user", content: "مرحبا" }])) });
        const t1 = Date.now() - t0; let n = 0; try { for await (const c of r.body) { n += c.length; } } catch (e) { /* */ }
        out.push({ model, status: r.status, first_ms: t1, total_ms: Date.now() - t0, bytes: n });
      } catch (e) { out.push({ model, error: String(e && e.name || e), ms: Date.now() - t0 }); } finally { clearTimeout(tm); }
    }
    return res.status(200).json({ ok: true, bench: out });
  }
  if (req.method !== "POST") return res.status(405).json({ ok: false, error: "POST" });
  const ip = String((req.headers["x-forwarded-for"] || "").split(",")[0] || "x").trim();
  const lim = limited(ip); if (lim) return res.status(429).json({ ok: false, error: lim });
  const body = typeof req.body === "string" ? (() => { try { return JSON.parse(req.body); } catch (e) { return null; } })() : req.body;
  if (!valid(body)) return res.status(400).json({ ok: false, error: "bad" });
  const tier = /^(fast|deep)$/.test(String(body.tier || "")) ? body.tier : "";
  const o = await open2(body.messages, { tools: body.tools, tier }, fetchFn);
  if (o.err) return res.status(o.err === "nokey" || o.err === "quota" ? 503 : o.err === "bad" ? 400 : 502).json({ ok: false, error: o.err, why: o.why || null });
  res.status(200); res.setHeader("content-type", "text/plain; charset=utf-8"); res.setHeader("cache-control", "no-store");
  const calls = await pump(o, t => res.write(t));
  // طلبات الأدوات في آخر البث بعد فاصل \u0001: ينفّذها المتصفح ويعيد النتائج في طلب لاحق
  if (calls.length) res.write("\n\u0001" + JSON.stringify(calls));
  res.end();
};
module.exports.toGemini = toGemini; module.exports.toGroq = toGroq; module.exports.valid = valid; module.exports.validTools = validTools; module.exports.open = open; module.exports.open2 = open2; module.exports.pump = pump;
