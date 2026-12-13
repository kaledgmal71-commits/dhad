// هوية نواة: نص النظام يحمل الحقائق المقرّرة ويمنع نسبتها لشركة أو بيئة مخترعة
const assert = require("assert"); let n = 0; const ok = (c, m) => { assert(c, m); n++; };
global.window = {}; global.document = {}; global.localStorage = { getItem() { return null; }, setItem() {} }; global.navigator = {};
require("../site/assets/nawa.llm.js");
const t = window.NawaLLM.system([], "Gemini");
ok(/مشروع «ضاد»/.test(t), "لا ينسبها لمشروع ضاد");
ok(/لا OpenAI ولا Google/.test(t), "لا يمنع نسبتها لشركة");
ok(/قيد البناء ولم يبدأ العمل بعد/.test(t), "لا يقرّر أن نموذجها الخاص لم يعمل بعد");
ok(/قل «لا أعرف»/.test(t), "لا يطلب الاعتراف بالجهل عمّا لم يُذكر");
ok(/خادم الموقع/.test(t), "لا يصف مسار الحوار العام");
const l = window.NawaLLM.system([], "Qwen3-8B");
ok(/على جهاز المستخدم نفسه/.test(l) && !/خادم الموقع/.test(l), "وصف النموذج المحلي خاطئ");
console.log("nawa-identity: " + n + " فحصًا ناجحًا");
