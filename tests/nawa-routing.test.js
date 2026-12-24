// توجيه الشات العام: المهام اللغوية العامة (تلخيص، اختصار، تجزئة، تحليل، تأليف، ترجمة، حوار…) يؤديها نموذج التوليد لا المحركات المحلية؛
// وتبقى المحركات المحلية صاحبة القرار في المصحف الحرفي والتشكيل وبرامج ضاد. يقيس صنفًا من الطلبات لا حالة واحدة.
let chromium;try{({chromium}=require('playwright'));}catch(e){console.log('تخطّي: playwright غير مثبّت');process.exit(0);}
const http=require('http'),fs=require('fs'),path=require('path');
const D=path.join(__dirname,'..','dist');if(!fs.existsSync(path.join(D,'nawa','index.html'))){console.log('تخطّي: لا dist');process.exit(0);}const T={'.html':'text/html;charset=utf-8','.css':'text/css','.js':'application/javascript','.json':'application/json','.svg':'image/svg+xml'};
const P=[
['تلخيص','لخّص لي هذا النص: الذكاء الاصطناعي فرع من علوم الحاسوب يهدف إلى بناء أنظمة تؤدي مهام تتطلب ذكاءً بشريًا كالفهم والتعلم والاستنتاج، وقد تطور بسرعة في العقد الأخير بفضل البيانات الضخمة والحوسبة.'],
['اختصار','اختصر هذه الجملة: إن من أهم الأمور التي ينبغي للمرء أن يحرص عليها في حياته هو أن يكون صادقًا مع نفسه ومع الآخرين في كل الأحوال'],
['تأليف','اكتب لي رسالة اعتذار قصيرة لمديري عن التأخر عن الاجتماع'],
['تأليف2','اكتب قصيدة قصيرة عن الغربة'],
['تجزئة','قسّم هذه الفقرة إلى جمل مستقلة: ذهب أحمد إلى السوق فاشترى خبزًا ثم عاد إلى البيت وأكل مع أمه'],
['تحليل','حلّل لي هذه الجملة نحويًا: يقرأ الطالبُ الكتابَ'],
['إعراب','أعرب: العلمُ نورٌ'],
['تشكيل','شكّل لي: ذهب الولد إلى المدرسة'],
['ترجمة','ترجم إلى الإنجليزية: أحب القراءة في المساء'],
['ترجمة2','what does this mean in Arabic: knowledge is power'],
['شرح','اشرح لي الفرق بين الفقه والأصول ببساطة'],
['عصف','أعطني خمس أفكار لمشروع برمجي صغير'],
['صياغة','أعد صياغة هذه الجملة بأسلوب رسمي: عايز أقولك إن الشغل خلص'],
['تصحيح','صحّح الأخطاء الإملائية: ذهبت الى المدرسه وقابلت صديقي احمد'],
['حوار','كيف حالك اليوم؟'],
['حوار2','من أنت وماذا تستطيع أن تفعل؟'],
['رياضيات','كم يساوي 17 ضرب 23؟'],
['برمجة','اكتب لي دالة بلغة بايثون تعكس نصًا'],
['ضاد','اكتب برنامجًا بلغة ضاد يطبع مرحبا'],
['نقد','قيّم لي هذه الفكرة: تطبيق لتعليم الأطفال القرآن بالألعاب'],
['خطة','ضع لي خطة مذاكرة لأسبوع لمادة النحو'],
['استخراج','استخرج الأسماء من هذا النص: قابل خالد وسارة ومحمدًا في القاهرة'],
['مقارنة','قارن بين بايثون وجافاسكربت في جدول'],
['بريد','اكتب بريدًا إلكترونيًا لطلب إجازة'],
['سؤال_عام','ما عاصمة اليابان؟'],
['فقه','ما حكم الوضوء بماء البحر؟'],
['قرآن','اقرأ لي سورة الإخلاص'],
['تلخيص2','لخص لي الكتاب التالي في سطرين: كتاب الأمير لميكافيلي'],
['رد_عامي','ازاي اتعلم البرمجة من الصفر؟'],
['تخريج1','خرّج لي حديث إنما الأعمال بالنيات'],
['تخريج2','خرج لي هذا الحديث: من غشنا فليس منا'],
['تخريج3','تخريج حديث كلمتان خفيفتان على اللسان'],
['تخريج4','أين ورد حديث لا ضرر ولا ضرار؟'],
['تخريج5','ما درجة حديث طلب العلم فريضة على كل مسلم؟'],
['تخريج6','هل حديث الدين النصيحة صحيح؟ وأين أخرجه مسلم؟'],
];
const LOCAL=new Set(['تشكيل','ضاد','قرآن']);
const srv=http.createServer((q,r)=>{let u=decodeURIComponent(q.url.split('?')[0]);let f=path.join(D,u);if(u.endsWith('/'))f=path.join(f,'index.html');if(!fs.existsSync(f)){r.statusCode=404;return r.end();}r.setHeader('content-type',T[path.extname(f)]||'application/octet-stream');r.end(fs.readFileSync(f));});
srv.listen(0,async()=>{const port=srv.address().port;const b=await chromium.launch();let pass=0,fail=0;
 for(const [n,t] of P){const p=await b.newPage();let hit=0;
  await p.route(/^(?!http:\/\/localhost)/,r=>r.abort());
  await p.route('**/api/chat',r=>{hit++;r.fulfill({status:200,contentType:'text/plain;charset=utf-8',body:'‹LLM›'})});
  await p.goto('http://localhost:'+port+'/nawa/',{waitUntil:'load'});await p.waitForTimeout(700);
  await p.fill('textarea',t);await p.keyboard.press('Enter');await p.waitForTimeout(6500);
  const tx=await p.evaluate(()=>{const a=[...document.querySelectorAll('.tx')];return a.length?a[a.length-1].innerText:''});
  const want=!LOCAL.has(n);let good=want?hit>0:hit===0;
  if(n==='تشكيل')good=good&&!/^\s*لَ?ي\s*:/.test(tx)&&/الْوَلَدِ|الْوَلَدُ/.test(tx);
  if(good)pass++;else{fail++;console.log('FAIL',n,hit?'LLM':'محلي',tx.slice(0,60));}await p.close();}
 console.log('نجح',pass,'فشل',fail);await b.close();srv.close();process.exit(fail?1:0);});
