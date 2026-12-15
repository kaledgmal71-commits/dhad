// يولّد جسم طلب create_deployment كاملًا من ملفات المستودع نفسها، فلا يُكتب رقم بيد أحد.
// الاستعمال: node deploy/request.js [SHA]  (الافتراضي HEAD، ويُرفض إن لم يكن مدفوعًا إلى origin/main)
const fs = require("fs"), path = require("path"), cp = require("child_process"), crypto = require("crypto");
const ROOT = path.join(__dirname, "..");
const PROJECT = "prj_zExJcvI2MQo901ZOlMDYarG8Uamv";
const REFS = ["vercel.json", "api/keepalive.js", "api/run.js", "api/chat.js", "api/agent.js"];
function build(sha) {
  if (!/^[0-9a-f]{40}$/.test(sha)) throw new Error("SHA كامل (٤٠ خانة) مطلوب");
  const tpl = fs.readFileSync(path.join(__dirname, "build.js.tpl"), "utf8");
  if (!tpl.includes("__SHA__")) throw new Error("القالب بلا __SHA__");
  const files = [
    { file: "build.js", encoding: "utf-8", data: tpl.replace(/__SHA__/g, sha) },
    { file: "package.json", encoding: "utf-8", data: fs.readFileSync(path.join(__dirname, "package.json"), "utf8") },
  ];
  for (const f of REFS) {
    const src = fs.readFileSync(path.join(ROOT, f));
    files.push({ file: f, sha: crypto.createHash("sha1").update(src).digest("hex"), size: src.length });
  }
  return { name: "dhad-lang", project: PROJECT, files };
}
module.exports = { build, REFS };
if (require.main === module) {
  const git = a => cp.execSync("git " + a, { cwd: ROOT, encoding: "utf8" }).trim();
  const sha = process.argv[2] || git("rev-parse HEAD");
  try { git("fetch -q origin main"); if (!git("branch -r --contains " + sha).split("\n").some(l => l.trim() === "origin/main")) throw 0; }
  catch (e) { console.error("✗ الإيداع " + sha + " غير مدفوع إلى origin/main؛ ادفع أولًا"); process.exit(1); }
  console.log(JSON.stringify(build(sha)));
}
