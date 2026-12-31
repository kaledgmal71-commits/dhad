// Verdict class of a scholar's statement on a hadith, by ordered rules on the unvocalized text.
// s sahih, h hasan, d da'if, w mawdu', u undecided. A rule-based reading, not the scholar's own class.
const strip = (t) =>
  String(t ?? "")
    .replace(/[\u064B-\u065F\u0670\u0640]/g, "")
    .replace(/[إأآ]/g, "ا")
    .replace(/\s+/g, " ");
export function verdict(text) {
  const t = strip(text).slice(0, 240);
  if (/موضوع|مكذوب|لا اصل له|باطل/.test(t)) return "w";
  if (/(لا|ليس|غير)\s+(ب)?(ال)?(صح|ثابت)|ضعيف|ضعفه|ضعف |منكر|واه|متروك|شاذ|لا يثبت|مرسل|منقطع/.test(t)) return "d";
  if (/حسن/.test(t)) return "h";
  if (/صحيح|صححه|صحح |ثابت|ثقات|رجاله ثقات/.test(t)) return "s";
  return "u";
}
