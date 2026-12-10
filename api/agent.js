// واجهة عامل نواة: تُستدعى من مهام GitHub Actions في هذا المستودع وحدها. التوثيق برمز OIDC الذي تصدره GitHub للمهمة،
// فلا أسرار تُنسخ بين المنصتين: يُتحقق من التوقيع ومن المستودع والفرع والجمهور، ثم يُمرَّر الطلب إلى جيميناي بسقف أكبر.
const crypto = require("crypto");
const chat = require("./chat.js");
const ISS = "https://token.actions.githubusercontent.com", AUD = "nawa-agent", REPO = process.env.AGENT_REPO || "kaledgmal71-commits/dhad";
let jwks = null, jwksAt = 0;
async function keyFor(kid, fetchFn) {
  if (!jwks || Date.now() - jwksAt > 3600000 || !jwks.keys.some(k => k.kid === kid)) { jwks = await (await fetchFn(ISS + "/.well-known/jwks")).json(); jwksAt = Date.now(); }
  return jwks.keys.find(k => k.kid === kid);
}
const b64 = s => Buffer.from(s.replace(/-/g, "+").replace(/_/g, "/"), "base64");
async function verify(token, fetchFn, now) {
  const p = String(token || "").split("."); if (p.length !== 3) return "format";
  let h, c; try { h = JSON.parse(b64(p[0]).toString()); c = JSON.parse(b64(p[1]).toString()); } catch (e) { return "format"; }
  if (h.alg !== "RS256") return "alg";
  const jwk = await keyFor(h.kid, fetchFn); if (!jwk) return "kid";
  const ok = crypto.verify("RSA-SHA256", Buffer.from(p[0] + "." + p[1]), crypto.createPublicKey({ key: jwk, format: "jwk" }), b64(p[2]));
  if (!ok) return "sig";
  const t = Math.floor((now || Date.now()) / 1000);
  if (c.iss !== ISS || c.aud !== AUD || c.repository !== REPO || c.ref !== "refs/heads/main" || !(c.exp > t)) return "claims";
  return null;
}
module.exports = async (req, res, fetchFn) => {
  fetchFn = fetchFn || fetch;
  if (req.method !== "POST") return res.status(405).json({ ok: false, error: "POST" });
  const bad = await verify(String(req.headers.authorization || "").replace(/^Bearer /, ""), fetchFn).catch(() => "verify");
  if (bad) return res.status(401).json({ ok: false, error: "auth" });
  const b = typeof req.body === "string" ? (() => { try { return JSON.parse(req.body); } catch (e) { return null; } })() : req.body;
  if (!b || typeof b.prompt !== "string" || !b.prompt || b.prompt.length > 60000) return res.status(400).json({ ok: false, error: "bad" });
  const msgs = (b.system ? [{ role: "system", content: String(b.system).slice(0, 20000) }] : []).concat([{ role: "user", content: b.prompt }]);
  const o = await chat.open(chat.toGemini(msgs, { maxOutputTokens: Math.min(+b.maxTokens || 4000, 8000), json: !!b.json, search: !!b.search, temperature: b.temperature }), fetchFn, 60000);
  if (o.err) return res.status(o.err === "quota" || o.err === "nokey" ? 503 : 502).json({ ok: false, error: o.err, why: o.why || null });
  const dec = new TextDecoder(); let buf = "", text = "";
  for await (const chunk of o.r.body) {
    buf += dec.decode(chunk, { stream: true }); let i;
    while ((i = buf.indexOf("\n")) >= 0) { const line = buf.slice(0, i).trim(); buf = buf.slice(i + 1); if (!line.startsWith("data:")) continue; try { const j = JSON.parse(line.slice(5)); for (const p of ((((j.candidates || [])[0] || {}).content || {}).parts || [])) if (p.text) text += p.text; } catch (e) { /* سطر ناقص */ } }
  }
  return res.status(200).json({ ok: true, text });
};
module.exports.verify = verify;
