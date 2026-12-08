// واجهة العامل: التحقق من رمز OIDC (توقيع، مستودع، فرع، جمهور، انتهاء) وتمرير الطلب.
const crypto = require("crypto"); const h = require("../api/agent.js"); let f = 0;
const ck = (c, m) => { if (!c) { f++; console.log("✗", m); } };
const { publicKey, privateKey } = crypto.generateKeyPairSync("rsa", { modulusLength: 2048 });
const jwk = Object.assign(publicKey.export({ format: "jwk" }), { kid: "k1" });
const other = crypto.generateKeyPairSync("rsa", { modulusLength: 2048 });
const b = o => Buffer.from(JSON.stringify(o)).toString("base64url");
function tok(c, key) { const hd = b({ alg: "RS256", kid: "k1" }), pl = b(Object.assign({ iss: "https://token.actions.githubusercontent.com", aud: "nawa-agent", repository: "kaledgmal71-commits/dhad", ref: "refs/heads/main", exp: Math.floor(Date.now() / 1000) + 600 }, c)); return hd + "." + pl + "." + crypto.sign("RSA-SHA256", Buffer.from(hd + "." + pl), key || privateKey).toString("base64url"); }
const jf = async () => new Response(JSON.stringify({ keys: [jwk] }));
const R = () => { const r = { code: 0, out: "", status(c) { r.code = c; return r; }, json(o) { r.out = JSON.stringify(o); return r; } }; return r; };
const sse = parts => new Response(new ReadableStream({ start(c) { const e = new TextEncoder(); for (const p of parts) c.enqueue(e.encode("data: " + JSON.stringify({ candidates: [{ content: { parts: [{ text: p }] } }] }) + "\n\n")); c.close(); } }));
(async () => {
  ck(await h.verify(tok({}), jf) === null, "رمز سليم");
  ck(await h.verify(tok({ repository: "evil/x" }), jf) === "claims", "مستودع غريب");
  ck(await h.verify(tok({ ref: "refs/heads/pr" }), jf) === "claims", "فرع غير main");
  ck(await h.verify(tok({ aud: "x" }), jf) === "claims", "جمهور خاطئ");
  ck(await h.verify(tok({ exp: 1 }), jf) === "claims", "منتهٍ");
  ck(await h.verify(tok({}, other.privateKey), jf) === "sig", "توقيع مزوّر");
  ck(await h.verify("a.b", jf) === "format", "شكل خاطئ");
  process.env.GEMINI_API_KEY = "K";
  let r = R(); await h({ method: "POST", headers: { authorization: "Bearer " + tok({}) }, body: { prompt: "س", json: true } }, r, async u => u.includes("jwks") ? jf() : sse(["{\"a\":", "1}"]));
  ck(r.code === 200 && JSON.parse(r.out).text === "{\"a\":1}", "تمرير الطلب");
  r = R(); await h({ method: "POST", headers: {}, body: { prompt: "س" } }, r, jf); ck(r.code === 401, "بلا رمز");
  console.log(f ? "فشل " + f : "نجح"); process.exit(f ? 1 : 0);
})();
