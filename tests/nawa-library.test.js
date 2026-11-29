// مكتبة النصوص على المسار الحقيقي بلا نموذج: أسئلة من أصناف شتى تُجاب بمقتطفات حرفية معزوّة. يحتاج الشبكة إلى مستودع المكتبة، فيُتخطّى إن تعذّر.
let chromium;try{({chromium}=require('playwright'));}catch(e){console.log('تخطّي: playwright غير مثبّت');process.exit(0);}
const http=require('http'),fs=require('fs'),path=require('path');
const dist=path.join(__dirname,'..','dist');if(!fs.existsSync(path.join(dist,'nawa','index.html'))){console.log('تخطّي: لا dist');process.exit(0);}
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css','.json':'application/json','.wasm':'application/wasm'};
const srv=http.createServer((q,r)=>{let u=decodeURIComponent(q.url.split('?')[0]);let f=path.join(dist,u);if(fs.existsSync(f)&&fs.statSync(f).isDirectory())f=path.join(f,'index.html');if(!fs.existsSync(f)){r.writeHead(404);return r.end();}r.writeHead(200,{'content-type':mime[path.extname(f)]||'application/octet-stream'});r.end(fs.readFileSync(f));});
const Q=[
['ما نواقض الوضوء','نواقض|الوضوء'],['ما حكم صلاة الجماعة','الجماعة'],['ما شروط وجوب الزكاة','الزكاة'],['ما حكم بيع الغرر','الغرر'],
['ما معنى حديث إنما الأعمال بالنيات','الأعمال|النيات|النية'],['حديث من كذب علي متعمدا','كذب'],['حديث الشفاعة يوم القيامة','الشفاع'],
['من هو أبو هريرة وما ترجمته','هريره'],['ترجمة الإمام مالك بن أنس','مالك'],['من هو سيبويه','سيبويه'],
['تفسير قوله تعالى وإذ قال ربك للملائكة إني جاعل في الأرض خليفة','خليفه'],['تفسير آية الربا','الربا'],
['ما معنى كلمة الكرم في اللغة','الكرم'],['ما معنى الصبر في لسان العرب','الصبر'],['ما تعريف القياس في أصول الفقه','القياس'],['ما هو النسخ في الأصول','النسخ'],
['ما حكم الجمع بين الصلاتين في السفر','الجمع'],['كيف أتوضأ وضوء النبي','وضوء'],
];
srv.listen(0,async()=>{const b=await chromium.launch();const p=await(await b.newContext()).newPage();
p.on('pageerror',e=>console.log('pageerror',e.message));
await p.goto('http://localhost:'+srv.address().port+'/nawa/');await p.waitForSelector('#in');
const ok=await p.evaluate(()=>fetch('https://huggingface.co/datasets/kaledgmal/nawa-corpus/resolve/main/README.md',{method:'HEAD'}).then(r=>r.ok,()=>false));
if(!ok){console.log('تخطّي: لا وصول إلى المكتبة');await b.close();srv.close();process.exit(0);}
const net=await p.evaluate(async()=>{const u='https://huggingface.co/datasets/kaledgmal/nawa-corpus/resolve/main/nawa_lugha.db',o={};try{const g=await fetch(u,{headers:{Range:'bytes=0-0'}});o.getUrl=g.url.slice(0,60);o.get=g.status+' '+g.headers.get('content-range');const f=g.url;for(const m of ['HEAD','GET']){try{const r=await fetch(f,{method:m,headers:m==='GET'?{Range:'bytes=0-9'}:{}});o[m+'fin']=r.status+' len='+r.headers.get('content-length')+' cr='+r.headers.get('content-range');}catch(e){o[m+'fin']='ERR '+e.message;}}try{const r=await fetch(u,{method:'HEAD'});o.headU=r.status+' len='+r.headers.get('content-length');}catch(e){o.headU='ERR '+e.message;}}catch(e){o.err=e.message;}return o;});console.log('NET',JSON.stringify(net));
const dbg=await p.evaluate(async()=>{const o={};for(const sh of ['lugha']){const t=Date.now();try{const r=await Promise.race([window.NawaRetrieve.search('ما نواقض الوضوء',[sh],true),new Promise((_,no)=>setTimeout(()=>no(new Error('timeout90')),90000))]);o[sh]=[r.length,Date.now()-t,r[0]&&r[0].text.slice(0,60)];}catch(e){o[sh]='ERR '+(e&&e.message||e);}}return o;});console.log('DEBUG',JSON.stringify(dbg));
if(process.env.DBGONLY){await b.close();srv.close();process.exit(0);}
let pass=0,fail=0;const nd=x=>x.replace(/[ً-ٰـ]/g,'').replace(/[إأآ]/g,'ا').replace(/ة/g,'ه').replace(/ى/g,'ي');
for(const [q,exp] of Q){const t0=Date.now();const n0=(await p.$$('#col .msg')).length;await p.fill('#in',q);await p.keyboard.press('Enter');
let l='';for(let i=0;i<60;i++){await p.waitForTimeout(1000);const m=await p.$$eval('#col .msg',n=>n.map(x=>x.innerText));l=m[m.length-1]||'';if(m.length>n0+1&&!/يُبحث في المكتبة/.test(l)&&l.length>5)break;}
const good=/«/.test(l)&&/—/.test(l)&&new RegExp(exp).test(nd(l));if(good)pass++;else fail++;
console.log(good?'OK  ':'FAIL',((Date.now()-t0)/1000).toFixed(1)+'s',q,'|',l.replace(/\s+/g,' ').slice(0,230));}
await b.close();srv.close();console.log('نجح',pass,'فشل',fail);process.exit(pass>=Q.length*0.7?0:1);});
