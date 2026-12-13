// يحرس وصفة النشر: يجب أن تذكر ملفي الشات والعامل ورقم الفحص، وأن تطابق المراجع ملفات المستودع الحالية
const fs = require("fs"), cp = require("child_process"), assert = require("assert");
const R = fs.readFileSync(__dirname + "/../deploy/README.md", "utf8");
let n = 0; const ok = (c, m) => { assert(c, m); n++; };
for (const f of ["api/chat.js", "api/agent.js", "api/keepalive.js", "api/run.js"]) {
  const src = fs.readFileSync(__dirname + "/../" + f), sha = require("crypto").createHash("sha1").update(src).digest("hex");
  ok(R.includes(f), "الوصفة لا تذكر " + f);
  const m = R.match(new RegExp('"file":"' + f.replace(/[.]/g, "\\.") + '","sha":"([0-9a-f]{40})","size":(\\d+)'));
  ok(m, "لا مرجع لـ " + f);
  ok(m[1] === sha && Number(m[2]) === src.length, "مرجع " + f + " قديم: الصحيح sha=" + sha + " size=" + src.length);
}
ok(R.includes("/api/chat?check=1"), "الوصفة لا تفرض فحص الشات قبل النشر");
console.log("deploy-recipe: " + n + " فحصًا ناجحًا");
