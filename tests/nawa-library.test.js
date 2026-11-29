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
const dbg=await p.evaluate(async()=>{await new Promise((ok,no)=>{const sc=document.createElement('script');sc.src='/assets/vfs/nawa.vfs.js';sc.onload=ok;sc.onerror=no;document.head.appendChild(sc);});
const u='https://huggingface.co/datasets/kaledgmal/nawa-corpus/resolve/main/nawa_fiqh.db',o=[];
for(const ck of [4096,65536,262144]){const t0=Date.now();let w;try{w=await NawaVfsLib.createDbWorker([{from:'inline',config:{serverMode:'full',requestChunkSize:ck,url:u}}],'/assets/vfs/sqlite.worker.js','/assets/vfs/sql-wasm.wasm',64*1024*1024);}catch(e){o.push([ck,'open ERR '+e.message]);continue;}
const tOpen=Date.now()-t0;
for(const [nm,q] of [['and2','"نواقض" AND "وضوء"'],['or4','"نواقض" OR "وضوء" OR "حكم" OR "صلاه"']]){const t1=Date.now(),b0=await w.worker.bytesRead;try{const r=await Promise.race([w.db.query('SELECT rowid,bm25(f) s FROM f WHERE f MATCH ? ORDER BY bm25(f) LIMIT 4',[q]),new Promise((_,no)=>setTimeout(()=>no(new Error('t60')),60000))]);o.push([ck,nm,'open'+tOpen,Date.now()-t1+'ms',((await w.worker.bytesRead)-b0)/1e6+'MB',r.length]);}catch(e){o.push([ck,nm,'ERR '+e.message]);}}}
return o;});console.log('DEBUG',JSON.stringify(dbg));
if(process.env.DBGONLY){await b.close();srv.close();process.exit(0);}
let pass=0,fail=0;const nd=x=>x.replace(/[ً-ٰـ]/g,'').replace(/[إأآ]/g,'ا').replace(/ة/g,'ه').replace(/ى/g,'ي');
for(const [q,exp] of Q){const t0=Date.now();const n0=(await p.$$('#col .msg')).length;await p.fill('#in',q);await p.keyboard.press('Enter');
let l='';for(let i=0;i<60;i++){await p.waitForTimeout(1000);const m=await p.$$eval('#col .msg',n=>n.map(x=>x.innerText));l=m[m.length-1]||'';if(m.length>n0+1&&!/يُبحث في المكتبة/.test(l)&&l.length>5)break;}
const good=/«/.test(l)&&/—/.test(l)&&new RegExp(exp).test(nd(l));if(good)pass++;else fail++;
console.log(good?'OK  ':'FAIL',((Date.now()-t0)/1000).toFixed(1)+'s',q,'|',l.replace(/\s+/g,' ').slice(0,230));}
await b.close();srv.close();console.log('نجح',pass,'فشل',fail);process.exit(pass>=Q.length*0.7?0:1);});
