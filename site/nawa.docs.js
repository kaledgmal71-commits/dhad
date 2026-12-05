// صفحات نواة الخاصة: دروس نواة، دليل نواة، شروح مكوّناتها بالرسوم. شريط نواة وتبويباتها هنا لا تبويبات ضاد.
const SITE = process.env.SITE_URL || 'https://dhad-lang-beta.vercel.app';
const TABS = [['/nawa/', 'المحادثة'], ['/nawa/learn/', 'دروس'], ['/nawa/guide/', 'الدليل'], ['/nawa/explain/', 'الشروح'], ['/nawa/live/', 'مباشر']];
const ICON = "data:image/svg+xml," + encodeURIComponent("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 512 512'><rect width='512' height='512' rx='96' fill='#9a6b12'/><text x='256' y='372' font-family='Cairo,Tahoma,sans-serif' font-size='320' font-weight='800' text-anchor='middle' fill='white'>ن</text></svg>");
const CONN_SVG = '<svg viewBox="0 0 24 24"><path d="M9 7V3m6 4V3M7 11h10v3a5 5 0 0 1-10 0v-3zM12 19v2"/></svg>';
const { lbar } = require('./layers.js');

// رأس نواة: نصفا الطبقتين + تبويباتها + الموصّلات والسمة
function header(active, chat) {
  const tabs = TABS.map(([h, t]) => `<a href="${h}"${h === active ? ' class="on"' : ''}>${t}</a>`).join('');
  const conn = chat ? `<button class="ibtn" id="openConn" title="الموصّلات">${CONN_SVG}<span>الموصّلات</span></button>`
    : `<a class="ibtn" href="/nawa/?connectors=1" title="الموصّلات">${CONN_SVG}<span>الموصّلات</span></a>`;
  const install = chat ? '<button class="ibtn" id="install" hidden><svg viewBox="0 0 24 24"><path d="M12 3v12m0 0l-4-4m4 4l4-4M5 19h14"/></svg><span>تثبيت التطبيق</span></button>' : '';
  return `<header class="top">${lbar('/nawa/')}
  <div class="in"><nav class="tabs">${tabs}</nav><div class="tools">${install}${conn}</div></div></header>`;
}

const head = (title, desc, path) => `<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title} — نواة NAWA</title><meta name="description" content="${desc}"><link rel="canonical" href="${SITE}${path}"><link rel="icon" href="${ICON}"><meta name="theme-color" content="#9a6b12">
<meta property="og:title" content="${title} — نواة"><meta property="og:description" content="${desc}"><meta property="og:type" content="website"><meta property="og:locale" content="ar_AR">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&display=swap" rel="stylesheet"><link rel="stylesheet" href="/assets/nawa.css"></head>`;
const THEME_JS = `<script>(function(){try{var t=localStorage.getItem('nawa-theme');if(t)document.documentElement.setAttribute('data-theme',t)}catch(e){}document.getElementById('theme').onclick=function(){var d=document.documentElement,c=d.getAttribute('data-theme')||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light'),n=c==='dark'?'light':'dark';d.setAttribute('data-theme',n);try{localStorage.setItem('nawa-theme',n)}catch(e){}}})();</script>`;
const shell = (title, desc, path, lead, body) => head(title, desc, path) + `<body>${header(path)}<main class="docs"><div class="dwrap"><h1>${title}</h1><p class="lead">${lead}</p>${body}</div></main>${THEME_JS}</body></html>`;

// ---------- رسوم بيانية (ألوانها من متغيرات السمة فتصلح للفاتح والداكن) ----------
const T = (x, y, s, o = {}) => `<text x="${x}" y="${y}" text-anchor="middle" class="${o.c || 't'}"${o.w ? ` font-weight="${o.w}"` : ''}>${s}</text>`;
const B = (x, y, w, h, l1, l2, k = '') => `<g class="bx ${k}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="10"/>${T(x + w / 2, y + (l2 ? h / 2 - 4 : h / 2 + 5), l1, { w: 700 })}${l2 ? T(x + w / 2, y + h / 2 + 15, l2, { c: 't s' }) : ''}</g>`;
const AR = (x1, y1, x2, y2) => `<path class="ar" d="M${x1} ${y1} L${x2} ${y2}" marker-end="url(#ah)"/>`;
const DEFS = '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" class="ahp"/></marker></defs>';
const svg = (w, h, inner, cap) => `<figure class="fig"><svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${cap}">${DEFS}${inner}</svg><figcaption>${cap}</figcaption></figure>`;

const FIG_FLOW = svg(760, 300,
  B(620, 120, 110, 60, 'الطلب', 'نص أو ملف') + AR(620, 150, 590, 150) +
  B(470, 120, 120, 60, 'المحلِّل', 'نوع الطلب والثقة') + AR(470, 150, 440, 150) +
  B(320, 120, 120, 60, 'المنسِّق', 'يختار المحركات', 'hi') + AR(320, 150, 290, 150) +
  B(20, 120, 90, 60, 'الرد', 'مع المسار') + AR(190, 150, 110, 150) +
  B(190, 40, 100, 44, 'الاسترجاع') + B(190, 96, 100, 44, 'التوليف') + B(190, 152, 100, 44, 'المنفذ المعزول') + B(190, 208, 100, 44, 'المشخِّص') + B(190, 264, 100, 30, 'الملف / الدليل') +
  `<path class="ar" d="M320 140 L290 62" marker-end="url(#ah)"/><path class="ar" d="M320 150 L290 118" marker-end="url(#ah)"/><path class="ar" d="M320 160 L290 174" marker-end="url(#ah)"/><path class="ar" d="M320 170 L290 226" marker-end="url(#ah)"/>` +
  B(320, 214, 120, 52, 'الذاكرة', 'عاملة · تجريبية · إجرائية', 'mem') + `<path class="ar d" d="M380 214 L380 182" marker-end="url(#ah)"/>`,
  'مسار الطلب داخل نواة: يُحلَّل أولًا، ثم يختار المنسّق المحركات اللازمة ويجمع نتائجها في ردّ واحد يرافقه مسار الخطوات.');

const FIG_SYNTH = svg(760, 230,
  B(630, 80, 110, 60, 'وصف الطلب') + AR(630, 110, 600, 110) +
  B(480, 80, 120, 60, 'أقرب برنامج', 'في القاعدة الموثَّقة') + AR(480, 110, 450, 110) +
  B(330, 80, 120, 60, 'تشغيل معزول', 'بحدّ للخطوات والزمن') + AR(330, 110, 300, 110) +
  B(180, 80, 120, 60, 'هل الناتج', 'هو الموثَّق؟', 'hi') +
  AR(180, 110, 140, 110) + B(20, 80, 120, 60, 'يُعرض مع ناتجه', 'ومعرّف مصدره') + T(160, 100, 'نعم', { c: 't s' }) +
  `<path class="ar" d="M240 140 L240 180" marker-end="url(#ah)"/>` + T(262, 163, 'لا', { c: 't s' }) +
  B(150, 180, 180, 40, 'إصلاح الأسماء المطبعية ثم إعادة التحقق') + AR(150, 200, 90, 200) + B(0, 182, 90, 36, '«لم يوجد»', 'بصراحة', 'warn'),
  'توليف الشيفرة: لا يخرج برنامج لم يؤيّده تشغيل فعلي؛ وإن تعذّر التحقق قال المحرك إنه لم يجد.');

const FIG_RETR = svg(760, 150,
  B(630, 45, 110, 60, 'النص', 'وثيقة أو استعلام') + AR(630, 75, 600, 75) +
  B(480, 45, 120, 60, 'التطبيع', 'ألف، ياء، هاء، بلا تشكيل') + AR(480, 75, 450, 75) +
  B(330, 45, 120, 60, 'المجزِّئ', 'BPE فوق حروف يونيكود') + AR(330, 75, 300, 75) +
  B(180, 45, 120, 60, 'فهرس مقلوب', 'رمز ← وثائقه وتكراره') + AR(180, 75, 150, 75) +
  B(20, 45, 130, 60, 'ترتيب BM25', 'أنسب المقاطع بمصدرها', 'hi'),
  'الاسترجاع: يبني فهرسه بنفسه من النصوص المعروضة، ثم يرتّب المقاطع بدرجة BM25 فوق رموز المجزِّئ.');

const FIG_STACK = svg(760, 250,
  B(540, 150, 200, 60, 'دوال رياضية', 'أسّ · لوغاريتم · تنشيط · عشوائي حتمي', 'ok') + AR(540, 180, 500, 180) +
  B(300, 150, 200, 60, 'مصفوفات', 'أشكال · بثّ · ضرب · اختزال', 'ok') + AR(300, 180, 260, 180) +
  B(60, 150, 200, 60, 'تفاضل تلقائي', 'انتشار عكسي متحقَّق بالفروق', 'ok') + `<path class="ar" d="M160 150 L160 120" marker-end="url(#ah)"/>` +
  B(60, 70, 200, 50, 'المحسِّنات', 'SGD · Adam', 'plan') + AR(260, 95, 300, 95) +
  B(300, 70, 200, 50, 'طبقات الانتباه', 'تضمين · انتباه · تطبيع', 'plan') + AR(500, 95, 540, 95) +
  B(540, 60, 200, 70, 'نموذج لغة', 'يُدرَّب على المدوّنة ويُحفظ', 'plan') +
  T(160, 235, 'منجز ومُختبَر', { c: 't s' }) + T(560, 30, 'قيد البناء', { c: 't s' }),
  'قاعدة الحساب العددي لتدريب النموذج: الطبقات المصمتة منجزة ومختبرة، والمقطّعة قيد البناء.');

// ---------- الدروس ----------
const lesson = (n, t, p, q) => `<section class="ls" id="l${n}"><div class="num">${n}</div><div><h2>${t}</h2>${p}${q ? `<a class="try" href="/nawa/?q=${encodeURIComponent(q)}">جرّب: ${q}</a>` : ''}</div></section>`;
const LEARN = shell('دروس نواة', 'خمسة دروس قصيرة لاستعمال نواة: الطلب، الملفات، التشكيل والفقه، التحقق بالتشغيل، تشخيص الأخطاء.', '/nawa/learn/',
  'خمسة دروس قصيرة تنقلك من أول طلب إلى العمل على ملفاتك.',
  lesson(1, 'أول طلب', '<p>اكتب ما تريد في الصندوق كما تقوله لزميل. تحلّل نواة الطلب أولًا فتعرف أهو كتابة برنامج أم شرح أم تشخيص خطأ أم عمل على ملف، ثم تشغّل المحركات اللازمة فقط. يرافق الردَّ «المسار»: الخطوات التي نفّذتها وما استندت إليه.</p><p>يمكنك أن تبدأ بالسلام وتتبعه بالطلب في الرسالة نفسها، فتردّ على الاثنين.</p>', 'من أنت وماذا تستطيع') +
  lesson(2, 'الإرفاق والربط', '<p><b>الإرفاق</b> للملف الخفيف الذي تريد عملًا عليه مرة واحدة: زر «+» ثم إرفاق ملفات أو صور أو مجلد. <b>الربط</b> للمكتبات الكبيرة التي تريدها مرجعًا دائمًا: تبقى في مكانها ولا تُنسخ، وتذهب نواة إليها وقت السؤال وتعود بما يخص سؤالك.</p><p>الأنواع المقروءة الآن: txt وmd وhtml وjson وcsv وdocx وepub.</p>', 'حلل هذا الملف') +
  lesson(3, 'التشكيل والفقه والمصادر', '<p><b>التشكيل:</b> اكتب «شكّل:» ثم النص، فيشكّله نموذج عصبي مدرَّب من الصفر داخل متصفحك دون خادم. أول استعمال ينزّل النموذج (نحو ١١ ميغابايت) ثم يُحفظ.</p><p><b>الفقه الشافعي:</b> اكتب «ابحث في الفقه الشافعي:» ثم سؤالك، فتعرض لك نواة نصوصًا حرفية من كتب المذهب بمواضعها (كتاب وجزء وصفحة) دون استنتاج.</p><p><b>نطاق البحث:</b> الزر بجوار صندوق الكتابة يحدّد من أين تأتي المعرفة: أوفلاين، أو أونلاين (ويكيبيديا العربية ومستودعات GitHub العامة)، أو الاثنان.</p>', 'ابحث في الفقه الشافعي: حكم الماء المشمس') +
  lesson(4, 'برامج متحقَّق منها', '<p>حين تطلب برنامجًا تبحث نواة عن أقرب برنامج مجرَّب في قاعدتها، وتشغّله في بيئة معزولة، ولا تعرضه إلا إن أعاد ناتجه الموثَّق. وإن لم تجد برنامجًا موثوقًا قالت ذلك صراحة ولم تختلق شيئًا.</p>', 'اكتب لي برنامج الأعداد الأولية') +
  lesson(5, 'تشخيص الخطأ', '<p>الصق الشيفرة ورسالة الخطأ. يصنّف المشخِّص الخطأ ويفسّره ويقترح الإصلاح، ويشير إلى السطر المعيب، ويقترح أقرب اسم صحيح إن كان الخطأ مطبعيًا.</p>', 'لماذا لا يعمل هذا؟ اطبع(عدادد)'));

// ---------- الدليل ----------
const row = (a, b) => `<tr><td><b>${a}</b></td><td>${b}</td></tr>`;
const GUIDE = shell('دليل نواة', 'مرجع نواة: ما هي، أنواع الطلبات، الإرفاق والربط، مصادر المعرفة، الذاكرة، وحالتها الراهنة.', '/nawa/guide/',
  'مرجع مختصر لما تفعله نواة وكيف تفعله.',
  `<h2>ما هي نواة</h2><p>ذكاء اصطناعي عربي يقوم على محركات متخصصة تُركَّب بحسب المهمة، وأجزاؤه كلها مكتوبة بلغة ضاد، ويتجه إلى نموذج خاص مدرَّب من الصفر على اللغة العربية والقرآن والسنة والفقه. تعمل في متصفحك داخل عامل مستقل، وليس لها خادم يستقبل طلبك أو ملفاتك؛ لا يخرج شيء من جهازك إلا استعلام المصادر العامة إن اخترت نطاق أونلاين.</p>
<h2>أنواع الطلبات</h2><table class="tb"><tbody>${row('كتابة برنامج', 'يوفَّق برنامج مجرَّب لوصفك ويُتحقَّق منه بالتشغيل قبل عرضه')}${row('تشغيل وتشخيص', 'تشغيل شيفرتك في بيئة معزولة، وتصنيف الخطأ واقتراح الإصلاح')}${row('شرح', 'جواب من نصوص المعرفة نفسها مع مصدره، ويمكن طلب التبسيط أو التعميق')}${row('تحليل ملف', 'قياس الملف المرفق واستخراج بنيته وأبرز مصطلحاته وأدلّ جمله')}${row('بحث في الملفات', 'جلب ما يخص السؤال من الملفات المربوطة')}${row('تشكيل', 'نموذج عصبي مدرَّب من الصفر يشكّل النص في المتصفح: «شكّل: …»')}${row('الفقه الشافعي', 'نصوص حرفية من كتب المذهب بمواضعها: «ابحث في الفقه الشافعي: …»')}${row('حوار', 'سلام وتعريف بالنفس وبيان القدرات')}</tbody></table>
<h2>الإرفاق والربط</h2><p>الإرفاق لعمل عابر على ملف أو صورة. الربط مرجع دائم لا ينسخ الملفات ولا يبني مكتبة داخلية؛ تذهب نواة إلى المكان وقت السؤال. في متصفحات الهاتف التي لا تتيح اختيار المجلد دائمًا يبقى الربط ما دامت الجلسة مفتوحة.</p>
<h2>الحوار العام</h2><p>الحوار والأسئلة العامة تُجاب بنموذج توليد مفتوح الأوزان يعمل مؤقتًا إلى حين اكتمال نموذج نواة الخاص المدرَّب من الصفر. يعمل على جهازك: يُنزَّل مرة واحدة ويُحفظ، ويحتاج متصفحًا يدعم WebGPU، فيبقى كل شيء على جهازك بلا مفاتيح ولا حسابات. كل نص يُنسب في الحوار إلى الله تعالى أو إلى النبي ﷺ أو إلى راوٍ يُطابَق حرفيًّا على المصادر المعروضة قبل أن يظهر، وما لم يثبت يُحذف ويُشار إلى حذفه، فلا يُختلق نص شرعي. المحركات (التشكيل والتصريف والفقه والويب والنطاق البحثي والبرمجة) تعمل أدواتٍ مستقلة وتبقى نتائجها من مصادرها.</p>
<h2>مصادر المعرفة</h2><p>نصوص المعرفة المضمّنة، وفهرس الفقه الشافعي، والملفات التي ترفقها أو تربطها. ويكيبيديا العربية والمصادر العامة ومستودعات GitHub تُستعلَم وقت السؤال، ونطاق البحث (أوفلاين، أونلاين، الاثنان) تختاره من الزر بجوار صندوق الكتابة. الموصّلات تُفتح من زر الموصّلات في أعلى الصفحة.</p>
<h2>الذاكرة</h2><p>ثلاثة أنواع: <b>عاملة</b> مؤقتة لحالة المهمة الجارية، و<b>تجريبية</b> دائمة لوقائع جرت ولكل منها مصدر وثقة، و<b>إجرائية</b> لمهارات لا تُعتمد إلا بدليل اختبار.</p>
<h2>الحالة الراهنة</h2><table class="tb"><tbody>${row('منجز', 'المُشكِّل العصبي، فهرس الفقه الشافعي، المحلِّل، المنسِّق، الاسترجاع، الذاكرة، المنفذ المعزول، التوليف المتحقَّق، المشخِّص، تحليل الملفات، الحوار، التطور الذاتي بضوابط، المجزِّئ، المصفوفات والتفاضل التلقائي')}${row('قيد البناء', 'ترييض الفقه (مخزن قواعد ومحرك استدلال)، نموذج لغوي خاص أكبر، المحسِّنات، طبقات الانتباه، نموذج لغة مدرَّب ومحفوظ، نوى حساب سريعة بـ WebAssembly')}${row('مخطَّط', 'قراءة PDF وصيغة .bok، قراءة الصور، الصوت، رابط المشاركة، تفرّع المحادثة')}</tbody></table>
<p>إجابات نواة مبنية على الاسترجاع بنصوصه ومواضعه، والقواعد الشفافة، والتحقق بالتشغيل، ومعها نماذج مدرَّبة من الصفر للتشكيل واللغة؛ ولذلك تقول «لم أجد» حين لا تجد، ولا تختلق.</p>`);

// ---------- شروح المكوّنات ----------
const comp = (n, t, p, io) => `<article class="cp"><h3>${t}</h3><p>${p}</p><div class="io">${io}</div><code class="mod">${n}</code></article>`;
const EXPLAIN = shell('شروح مكوّنات نواة', 'شرح كل مكوّن في نواة ووظيفته ومدخله ومخرجه، مع رسوم بيانية لمسار الطلب والاسترجاع والتوليف والقاعدة العددية.', '/nawa/explain/',
  'كل مكوّن في نواة وحدة مستقلة تعلن مدخلاتها ومخرجاتها، ويتحقق السجل منها عند كل تشغيل ويترك أثرًا قابلًا للفحص.',
  `<h2>مسار الطلب</h2>${FIG_FLOW}
<div class="cps">${comp('ضاد/نواة_مهام', 'المحلِّل', 'يفهم نوع الطلب ولغته ومتطلباته قبل أي تنفيذ. قواعده شفافة: لكل نوع دلائل موزونة، ويعيد الأدلة التي استند إليها مع نسبة الثقة.', 'يدخل: نص الطلب · يخرج: النوع والثقة والأدلة')}
${comp('ضاد/نواة_منسق', 'المنسِّق', 'يختار المحركات اللازمة من السجل ويشغّلها ويجمع نتائجها في ردّ واحد. المحرك غير المتاح يظهر في الخطة بحالة «غير متاح» ولا يُختلق له ناتج.', 'يدخل: الطلب والسياق · يخرج: الرد والمسار')}
${comp('ضاد/نواة_عقد', 'العقد والسجل', 'الأساس الذي تقوم عليه المحركات: كل محرك يعلن مدخلاته ومخرجاته وأنواعها، ويتحقق السجل منها عند كل تشغيل.', 'يدخل: تعريف المحرك · يخرج: أثر تشغيل قابل للفحص')}</div>
<h2>الاسترجاع والمعرفة</h2>${FIG_RETR}
<div class="cps">${comp('ضاد/نواة_مجزئ', 'المجزِّئ', 'يفكّك النص إلى رموز فرعية تُتعلَّم من المدوّنة بدمج الأزواج الأكثر تكرارًا فوق حروف يونيكود، مع رجوع إلى بايتات UTF-8 فلا يضيع نص: الترميز ثم الفك يعيدان النص حرفًا بحرف.', 'يدخل: نص · يخرج: رموز ومفردات')}
${comp('ضاد/نواة_استرجاع', 'محرك الاسترجاع', 'يفهرس الوثائق بنفسه ويجيب الاستعلام بترتيب BM25 فوق رموز المجزِّئ.', 'يدخل: وثائق واستعلام · يخرج: مقاطع مرتبة بمصدرها')}
${comp('ضاد/نواة_ذاكرة', 'الذاكرة', 'ثلاثة أنواع بفصل صريح بين المؤقت والدائم: عاملة، تجريبية، إجرائية. المهارة تبدأ فرضية ولا تُعتمد إلا بدليل اختبار.', 'يدخل: وقائع ومهارات · يخرج: ما يُستدعى وقت الحاجة')}
${comp('ضاد/نواة_استيعاب', 'الاستيعاب والموصّلات', 'يقطّع النصوص إلى مقاطع قابلة للفهرسة، ويعرّف الموصّل بوحدة تعلن اسمها ونوعها ودالة جلبها. لا يُسجَّل موصّل بلا دالة جلب حقيقية.', 'يدخل: مصدر خارجي · يخرج: مقاطع {عنوان، نص، مصدر}')}
${comp('ضاد/نواة_ملف', 'محلِّل الملفات', 'يقيس الملف المرفق كاملًا: القياسات والبنية وأبرز المصطلحات وأدلّ الجمل. كله قياس فعلي على النص المعروض.', 'يدخل: نص ملف · يخرج: قياسات وبنية وموجز')}
${comp('ضاد/نواة_دليل', 'محرك الدليل', 'يجيب عن أسئلة اللغة من نص الدليل والدروس والشروحات والمعجم بنصها الفعلي، بثلاثة مستويات: بسيط وعادي ومعمَّق. لا يعرض ما لا يطابق جذرًا من الطلب.', 'يدخل: سؤال ومستوى · يخرج: مقطع ومصدره')}</div>
<h2>الكتابة والتحقق</h2>${FIG_SYNTH}
<div class="cps">${comp('ضاد/نواة_توليف', 'التوليف المتحقَّق', 'يبحث عن أقرب برنامج مُتحقَّق منه، ويشغّله في المنفذ، ولا يقبله إلا إن أعاد ناتجه الموثَّق. ليس توليدًا حرًّا: لا تخرج شيفرة لم يؤيّدها تشغيل.', 'يدخل: وصف · يخرج: برنامج وناتجه أو «لم يوجد»')}
${comp('ضاد/نواة_منفذ', 'المنفذ المعزول', 'يشغّل الشيفرة في آلة فرعية بحدّ للخطوات وللزمن: لا حفظ ملفات ولا أثر على متغيرات المستدعي، وأي خطأ يعود نتيجةً لا استثناءً.', 'يدخل: شيفرة وحدود · يخرج: ناتج أو خطأ')}
${comp('ضاد/نواة_أخطاء', 'المشخِّص', 'يقرأ رسالة الخطأ ومعها الشيفرة فيصنّفها ويفسّرها ويقترح الإصلاح، ويشير إلى السطر المعيب وأقرب اسم عند الخطأ المطبعي.', 'يدخل: رسالة وشيفرة · يخرج: تصنيف وتفسير واقتراح')}
${comp('ضاد/نواة_تطور', 'التطور الذاتي', 'كل تغيير يبدأ فرضية ولا يثبت إلا باختبارات تُشغَّل فعلًا في المنفذ. البيئات: بحث ثم تجريب ثم إنتاج بلا قفز، والتغيير الحساس يحتاج موافقة بشرية، وكل خطوة تُدوَّن في سجل لا يُمحى.', 'يدخل: فرضية واختبارات · يخرج: قرار موثَّق')}
${comp('ضاد/نواة_حوار', 'الحوار', 'يميّز السلام والتحية والتعريف بالنفس وسؤال القدرات والشكر والوداع. لا يستولي على الطلبات الحقيقية: يعيد الباقي إلى المنسِّق.', 'يدخل: عبارة اجتماعية · يخرج: ردّ وبقية الطلب')}</div>
<h2>القاعدة العددية</h2>${FIG_STACK}
<div class="cps">${comp('ضاد/رياضيات', 'الدوال الرياضية', 'الأسّ واللوغاريتم والجيب وتمام الجيب والمماس القطعي والسيني وغاوس الخطأ ودوال التنشيط، ومولّد عشوائي حتمي. خطأ نسبي لا يتجاوز ١e-١٢ في المدى المعتاد.', 'مكتوبة بضاد بلا اعتماد على مضيف')}
${comp('ضاد/مصفوفات', 'المصفوفات', 'مصفوفات متعددة الأبعاد: الأشكال والبثّ كما في NumPy والضرب والاختزال. إعادة التشكيل تشارك البيانات بلا نسخ.', 'تمثيل: بيانات مسطحة وشكل')}
${comp('ضاد/تفاضل', 'التفاضل التلقائي', 'كل عملية تبني عقدة، والانتشار العكسي يرتّبها طوبولوجيًا ويراكم التدرجات. تُتحقَّق التدرجات بالفروق المنتهية في الاختبارات.', 'يدخل: خسارة · يخرج: تدرجات الأوزان')}</div>`);


// ---------- نافذة مباشرة: تقرأ حالة العمل الدائم من المستودع العام (raw + واجهة Actions) وتحدّث نفسها ----------
const LIVE_CSS = `<style>
.lv{display:grid;gap:14px;margin-top:8px}.lv .row{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}
.lv .card{border:1px solid var(--line);background:var(--panel);border-radius:14px;padding:16px 18px}
.lv .card h3{margin:0 0 8px;font-size:16px}.lv .st{display:flex;align-items:center;gap:10px;font-weight:800;font-size:20px}
.lv .dot{width:12px;height:12px;border-radius:50%;background:#999;flex:none}.lv .dot.on{background:#2e9e5b;box-shadow:0 0 0 0 rgba(46,158,91,.6);animation:p 1.8s infinite}.lv .dot.off{background:#c0392b}
@keyframes p{70%{box-shadow:0 0 0 10px rgba(46,158,91,0)}100%{box-shadow:0 0 0 0 rgba(46,158,91,0)}}
.lv .k{color:var(--muted,#7a7468);font-size:13.5px}.lv .v{font-weight:700}.lv table{width:100%;border-collapse:collapse;font-size:14px}
.lv td,.lv th{padding:6px 8px;border-bottom:1px solid var(--line);text-align:right}.lv th{font-weight:700;color:var(--muted,#7a7468)}
.lv pre{margin:0;white-space:pre-wrap;word-break:break-word;font:12.5px/1.6 ui-monospace,Menlo,monospace;max-height:260px;overflow:auto;direction:ltr;text-align:left}
.lv .pipe{display:flex;gap:6px;margin:8px 0}.lv .pipe span{flex:1;text-align:center;padding:5px 0;border-radius:8px;border:1px solid var(--line);font-size:13.5px;color:var(--muted,#7a7468)}.lv .pipe span.cur{background:var(--acc);color:#fff;border-color:var(--acc);font-weight:700}
.lv .ok{color:#2e9e5b}.lv .bad{color:#c0392b}.lv .bar{height:8px;border-radius:6px;background:var(--line);overflow:hidden}.lv .bar i{display:block;height:100%;background:var(--acc)}
</style>`;
const LIVE_JS = `<script>(function(){
var R='https://raw.githubusercontent.com/kaledgmal71-commits/dhad/',A='https://api.github.com/repos/kaledgmal71-commits/dhad/';
var $=function(i){return document.getElementById(i)};
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function ago(t){if(!t)return '—';var s=Math.max(0,(Date.now()-new Date(t).getTime())/1000);if(s<90)return 'قبل لحظات';if(s<5400)return 'قبل '+Math.round(s/60)+' دقيقة';if(s<172800)return 'قبل '+Math.round(s/3600)+' ساعة';return 'قبل '+Math.round(s/86400)+' يوم'}
function dur(t){if(!t)return '—';var m=Math.round((Date.now()-new Date(t).getTime())/60000);return m<60?m+' د':Math.floor(m/60)+' س '+(m%60)+' د'}
function num(n){return Number(n||0).toLocaleString('ar-EG')}
function get(u,j){return fetch(u,{cache:'no-store'}).then(function(r){if(!r.ok)throw new Error(r.status);return j?r.json():r.text()})}
var NAMES={'steward':'المناوب','train':'التدريب','ingest':'محطة البيانات','ingest-par':'استيعاب متوازٍ','prepare':'التجهيز','tpu-probe':'فحص TPU','builder':'خط التحقق','collect':'الجمع'};
var ST=[['data','بيانات'],['prep','تجهيز'],['train','تدريب'],['eval','تقييم']];
function render(q,m,runs,log){
  var act=(runs||[]).filter(function(r){return r.status==='in_progress'||r.status==='queued'});
  var alive=runs?act.length>0:!!(q&&q.running), last=(runs&&runs[0])?runs[0].updated_at:null;
  $('state').innerHTML='<span class="dot '+(alive?'on':'off')+'"></span><span>'+(alive?'تعمل الآن':'لا نشاط ظاهر')+'</span>';
  $('stateSub').textContent=alive?(runs?act.length+' مهمة جارية: '+act.map(function(r){return NAMES[r.name]||r.name}).filter(function(x,i,a){return a.indexOf(x)===i}).join('، '):'تدريب جارٍ'):(runs?'آخر نشاط '+ago(last):'تعذّرت قراءة التشغيلات الآن');
  var run=q&&q.running;
  $('train').innerHTML=run?('<div class="v">'+esc(run.id)+'</div><div class="k">المحاولة '+esc(run.tries||1)+' · أُرسل '+ago(run.dispatched)+' · مدّته '+dur(run.dispatched)+'</div><div class="k">'+esc(Object.keys(run.inputs||{}).filter(function(k){return /preset|hours|steps|lib|hf_repo|muon/.test(k)}).map(function(k){return k+'='+run.inputs[k]}).join(' · '))+'</div>'):'<div class="k">لا تدريب جارٍ في هذه اللحظة'+((q&&q.hold_until&&new Date(q.hold_until)>new Date())?'؛ المحاولة التالية '+esc(new Date(q.hold_until).toLocaleTimeString('ar-EG',{hour:'2-digit',minute:'2-digit'})):'')+'</div>';
  var L=q&&q.ladder;
  if(L){var h=(L.history||[]).slice(-6).reverse().map(function(x){return '<tr><td>'+x.level+'</td><td class="'+(x.ok?'ok':'bad')+'">'+(x.ok?'اجتاز':'لم يجتز')+'</td><td>'+esc(ago(x.t))+'</td></tr>'}).join('');
    var pipe='<div class="pipe">'+ST.map(function(x){return '<span class="'+(x[0]===L.station?'cur':'')+'">'+x[1]+'</span>'}).join('')+'</div>';
    var hold=(q.hold_until&&new Date(q.hold_until)>new Date())?'<div class="k">إعادة المحاولة '+esc(new Date(q.hold_until).toLocaleTimeString('ar-EG'))+'</div>':'';
    $('ladder').innerHTML='<div class="st">المستوى '+num(L.level)+'</div>'+pipe+hold+(Object.keys(L.attempts||{}).length?'<div class="k">محاولات إعادة: '+Object.keys(L.attempts).map(function(k){return 'م'+k+'×'+L.attempts[k]}).join('، ')+'</div>':'')+(L.stuck?'<div class="bad">تعثّر المستوى '+L.stuck.level+' (للتدخل)</div>':'')+(h?'<table><tr><th>مستوى</th><th>الحكم</th><th>متى</th></tr>'+h+'</table>':'<div class="k">لم يُحكم على مستوى بعد</div>');}
  else $('ladder').innerHTML='<div class="k">—</div>';
  var d=(q&&q.done||[]).slice(-6).reverse().map(function(x){return '<tr><td>'+esc(x.id)+'</td><td class="'+(x.result==='ok'?'ok':'bad')+'">'+(x.result==='ok'?'نجح':'فشل')+'</td><td>'+esc(ago(x.dispatched))+'</td></tr>'}).join('');
  $('done').innerHTML=d?'<table><tr><th>العنصر</th><th>النتيجة</th><th>متى</th></tr>'+d+'</table>':'<div class="k">—</div>';
  if(m){var P=m.prep||{};var rows=Object.keys(m.sources||{}).map(function(k){var s=m.sources[k],p=P[k]||{};return '<tr><td>'+esc(k)+'</td><td>'+num(s.docs_out)+'</td><td>'+num(Math.round(s.chars_out/1e6))+' م</td><td>'+(p.raw?num(p.prepared||0)+'/'+num(p.raw):'—')+'</td><td>'+(p.morph_cov!=null?Math.round(p.morph_cov*100)+'٪':'—')+'</td></tr>'}).join('');
    $('data').innerHTML='<div class="st">'+num(Math.round((m.totals.chars||0)/1e6))+' مليون حرف</div><div class="k">'+num(m.totals.docs)+' وثيقة مقبولة · '+num(m.totals.sources)+' مصدر · آخر تحديث '+ago(m.updated)+'</div><table><tr><th>المصدر</th><th>وثائق</th><th>حجم</th><th>مجهّز</th><th>تغطية صرفية</th></tr>'+rows+'</table>';
    var lg=(m.log||[]).slice(-5).reverse().map(function(x){return '<tr><td>'+esc(x.source)+'</td><td>'+num(x.kept)+'/'+num(x.read)+'</td><td>'+esc(ago(x.t))+'</td></tr>'}).join('');
    $('dlog').innerHTML=lg?'<table><tr><th>المصدر</th><th>مقبول/مقروء</th><th>متى</th></tr>'+lg+'</table>':'';}
  else $('data').innerHTML='<div class="k">لم تبدأ محطة البيانات بعد</div>';
  $('runs').innerHTML=(runs||[]).slice(0,8).map(function(r){var c=r.status!=='completed'?'جارٍ':(r.conclusion==='success'?'نجح':(r.conclusion==='cancelled'?'أُلغي':'فشل'));return '<tr><td>'+esc(NAMES[r.name]||r.name)+'</td><td class="'+(c==='نجح'?'ok':(c==='جارٍ'?'':'bad'))+'">'+c+'</td><td>'+esc(ago(r.updated_at))+'</td></tr>'}).join('');
  var t=(log||'').trim().split('\\n').filter(function(l){return l&&!/Warning|NbConvert|mistune|cells\\[|text = re/.test(l)}).slice(-12).join('\\n');
  $('log').textContent=t||'—';
  var W=(m&&m.workers)||[];$('nodes').innerHTML='<table><tr><th>العقدة</th><th>البطاقة</th><th>آخر نبض</th></tr><tr><td>GitHub Actions</td><td>—</td><td class="ok">دائم</td></tr><tr><td>Kaggle</td><td>GPU</td><td>'+((q&&q.hold_until&&new Date(q.hold_until)>new Date())?'<span class="bad">حصة</span>':'متاح')+'</td></tr>'+W.map(function(w){return '<tr><td>'+esc(w.node)+'</td><td>'+esc(w.gpu||'—')+'</td><td>'+esc(ago(w.t))+'</td></tr>'}).join('')+'</table>';
  if(LV&&L){var hs={};(L.history||[]).forEach(function(x){if(x.ok)hs[x.level]=1});
    $('levels').innerHTML='<table><tr><th>#</th><th>المستوى</th><th>الحالة</th></tr>'+LV.levels.map(function(l){var st=hs[l.id]?'<span class="ok">اجتاز</span>':(l.id===L.level?'<b>الحالي</b>':((l.needs||[]).some(function(f){return (L.features||[]).indexOf(f)<0})?'<span class="k">ينتظر '+esc((l.needs||[]).join('، '))+'</span>':'<span class="k">قادم</span>'));return '<tr><td>'+l.id+'</td><td>'+esc(l.name)+'</td><td>'+st+'</td></tr>'}).join('')+'</table>';}
  $('upd').textContent='تحديث '+new Date().toLocaleTimeString('ar-EG');
}
var cnt=0,lastRuns=null,LV=null;
function tick(){
  var q=null,m=null,runs=lastRuns,log=null,n=5,fetchRuns=(cnt++%3===0);
  function done(){if(--n===0)render(q,m,runs,log)}
  get(R+'main/tools/ops/queue.json',1).then(function(x){q=x}).catch(function(){}).then(done);
  get(R+'builder-results/lm/data-metrics.json',1).then(function(x){m=x}).catch(function(){}).then(done);
  (fetchRuns?get(A+'actions/runs?per_page=12',1).then(function(x){runs=lastRuns=x.workflow_runs}).catch(function(){}):Promise.resolve()).then(done);
  get(R+'main/tools/ops/ladder.json',1).then(function(x){LV=x}).catch(function(){}).then(done);
  get(R+'builder-results/lm/last-log.txt',0).then(function(x){log=x}).catch(function(){}).then(done);
}
tick();setInterval(tick,60000);
})();</script>`;
const LIVE = shell('نواة مباشرة', 'ما تفعله نواة الآن: التدريب الجاري والسلّم ومحطة البيانات وآخر التشغيلات، يتجدد وحده.',
  '/nawa/live/', 'حالة العمل الدائم كما هي الآن.',
  `${LIVE_CSS}<div class="lv">
<div class="card"><div id="factory"></div></div>
<div class="card"><div class="st" id="state">…</div><div class="k" id="stateSub"></div><div class="k" id="upd"></div></div>
<div class="row"><div class="card"><h3>التدريب الجاري</h3><div id="train"></div></div><div class="card"><h3>السلّم</h3><div id="ladder"></div></div></div>
<div class="row"><div class="card"><h3>محطة البيانات</h3><div id="data"></div><div id="dlog"></div></div><div class="card"><h3>آخر تدريبات الطابور</h3><div id="done"></div></div></div>
<div class="row"><div class="card"><h3>المستويات</h3><div id="levels"></div></div><div class="card"><h3>العُقد</h3><div id="nodes"></div></div></div>
<div class="row"><div class="card"><h3>آخر التشغيلات</h3><table id="runs"></table></div><div class="card"><h3>سجل التدريب</h3><pre id="log"></pre></div></div>
</div>${LIVE_JS}<script src="/assets/nawa.factory.js"></script>`);

module.exports = { header, pages: { 'nawa/live/index.html': LIVE, 'nawa/learn/index.html': LEARN, 'nawa/guide/index.html': GUIDE, 'nawa/explain/index.html': EXPLAIN }, urls: ['/nawa/live/', '/nawa/learn/', '/nawa/guide/', '/nawa/explain/'] };
