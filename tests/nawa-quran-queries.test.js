// أسئلة المصحف بصيغ متنوعة تُجاب بالاسترجاع الحرفي بلا نموذج (مدوّنة إيجابية)، والكلام العادي لا يُخطَف (مدوّنة سلبية)
let chromium;try{({chromium}=require('playwright'));}catch(e){console.log('تخطّي: playwright غير مثبّت');process.exit(0);}
const http=require('http'),fs=require('fs'),path=require('path');
const dist=path.join(__dirname,'..','dist');if(!fs.existsSync(path.join(dist,'nawa','index.html'))){console.log('تخطّي: لا dist');process.exit(0);}
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css','.json':'application/json'};
const srv=http.createServer((q,r)=>{let u=decodeURIComponent(q.url.split('?')[0]);let f=path.join(dist,u);if(fs.existsSync(f)&&fs.statSync(f).isDirectory())f=path.join(f,'index.html');if(!fs.existsSync(f)){r.writeHead(404);return r.end();}r.writeHead(200,{'content-type':mime[path.extname(f)]||'application/octet-stream'});r.end(fs.readFileSync(f));});
const POS=[
['أكمل: الحمد لله رب','الفاتحة'],['أكمل الآية الحمد لله رب العالمين','الفاتحة'],['اكمل قوله تعالى: إنا أعطيناك','الكوثر'],['أتمم الآية: قل أعوذ برب','الفلق|الناس'],
['تابع: وما أرسلناك إلا','الأنبياء'],['ما الآية التي فيها: لا إكراه في الدين','البقرة'],['أين وردت: إن مع العسر يسرا','الشرح'],['من أي سورة: وإذا قرئ القرآن فاستمعوا','الأعراف'],
['في أي آية قوله: ولقد يسرنا القرآن للذكر','القمر'],['في أي سورة: ألهاكم التكاثر','التكاثر'],['اذكر آية الكرسي','البقرة'],['اقرأ آية الكرسي','البقرة'],
['اقرأ سورة الفاتحة آية 2','الفاتحة'],['اذكر لي سورة الكوثر آية 1','الكوثر'],['هات سورة الناس آية 6','الناس'],['أكمل الآية: اليوم أكملت لكم','المائدة'],
['كمّل الآية: اليوم أكملت لكم','المائدة'],['كمل الآية اليوم أكملت لكم','المائدة'],['ما بعد: اليوم أكملت لكم','المائدة'],
['ما تتمة قوله تعالى اليوم أكملت لكم','المائدة'],['اقرأ سورة الإخلاص','الإخلاص'],['اقرأ سورة الكوثر كاملة','الكوثر'],['اذكر سورة الفلق','الفلق'],
['ما هي سورة البقرة آية 255','البقرة'],['آية 255 من سورة البقرة','البقرة'],['البقرة 255','البقرة'],['سورة الإخلاص آية 3','الإخلاص'],
];
const NEG=[['كيف حالك اليوم؟','@@'],['ما الفرق بين الفاعل والمفعول به','@@'],['اشرح لي سورة النور','@@'],['ما هو الحج وأركانه','@@'],['أين ورد الحديث عن النية','@@'],['اقرأ لي قصة قصيرة','@@'],['اذكر لي أركان الإسلام','@@'],['شكّل: ذهب الولد إلى المدرسة','@@'],['ما إعراب الحمد لله','@@'],['هات مثالا على الفاعل','@@'],['في أي سنة فتحت مكة','@@'],['ما حكم الصلاة بعد العصر','@@'],['أكمل الجملة: ذهب الولد إلى','@@'],['من أي بلد أنت','@@']];
srv.listen(0,async()=>{const b=await chromium.launch();const p=await(await b.newContext()).newPage();
await p.goto('http://localhost:'+srv.address().port+'/nawa/');await p.waitForSelector('#in');let pass=0,fail=0;
const last=async q=>{await p.fill('#in',q);await p.keyboard.press('Enter');await p.waitForTimeout(2500);const m=await p.$$eval('#col .msg',n=>n.map(x=>x.innerText));return m[m.length-1]||'';};
const nd=x=>x.replace(/[\u064B-\u0670\u0640]/g,'');
for(const [q,exp] of POS){const l=await last(q);if(new RegExp(exp).test(nd(l))&&/الآية|﴿/.test(l))pass++;else{fail++;console.log('FAIL',q,l.slice(0,80));}}
for(const [q] of NEG){const l=await last(q);if(!/﴿/.test(l))pass++;else{fail++;console.log('FAIL خطف',q);}}
await b.close();srv.close();console.log('نجح',pass,'فشل',fail);process.exit(fail?1:0);});
