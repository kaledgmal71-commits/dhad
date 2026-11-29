// مصفوفة الاكتمال: كل صنف أسئلة × مسار الرد على الصفحة بلا نموذج. التصنيف آلي بحسب نص الرد: جدار (لا نموذج/تنزيل)، امتناع صريح، جواب. «جواب» لا يعني الصحة؛ الصحة تُقاس حيث يوجد مفتاح (المصحف).
// الاستعمال: node tools/lab/completeness.js [out.json]
const {chromium}=require('playwright');const http=require('http'),fs=require('fs'),path=require('path');
const root=path.join(__dirname,'..','..'),dist=path.join(root,'dist');
const mime={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css','.json':'application/json'};
const srv=http.createServer((q,r)=>{let u=decodeURIComponent(q.url.split('?')[0]);let f=path.join(dist,u);if(fs.existsSync(f)&&fs.statSync(f).isDirectory())f=path.join(f,'index.html');if(!fs.existsSync(f)){r.writeHead(404);return r.end();}r.writeHead(200,{'content-type':mime[path.extname(f)]||'application/octet-stream'});r.end(fs.readFileSync(f));});
const C=JSON.parse(fs.readFileSync(path.join(root,'tests','data','completeness.json'),'utf8'));
const WALL=/لم يُفعَّل نموذج التوليد|تنزيل ١ جيجابايت/, ABST=/(لم أجد|لا أعرف|خارج (?:نطاق|ما)|لا يتوفر|لا أملك|لا أستطيع)/;
srv.listen(0,async()=>{const b=await chromium.launch();const p=await(await b.newContext()).newPage();
await p.goto('http://localhost:'+srv.address().port+'/nawa/');await p.waitForSelector('#in');const out={};
for(const [cls,qs] of Object.entries(C)){out[cls]=[];for(const q of qs){const n0=(await p.$$('#col .msg')).length;await p.fill('#in',q);await p.keyboard.press('Enter');let l='',prev='',same=0;
for(let i=0;i<45;i++){await p.waitForTimeout(1000);const m=await p.$$eval('#col .msg',n=>n.map(x=>x.innerText));l=(m[m.length-1]||'').replace(/\s+/g,' ');
if(m.length>n0+1&&!/يُبحث في المكتبة/.test(l)&&l.length>5){if(l===prev)same++;else same=0;prev=l;if(same>=2)break;}}
out[cls].push({q,kind:WALL.test(l)?'جدار':ABST.test(l)?'امتناع':(/«/.test(l)&&/—/.test(l))?'استرجاع':'جواب',r:l.slice(0,Number(process.env.FULL||140))});}}
let T={w:0,a:0,x:0};const rows=[];
for(const [c,a] of Object.entries(out)){const w=a.filter(x=>x.kind==='جدار').length,x=a.filter(x=>x.kind==='امتناع').length,g=a.length-w-x;T.w+=w;T.x+=x;T.a+=g;rows.push(c.padEnd(14)+' (استرجاع '+a.filter(x=>x.kind==='استرجاع').length+') جواب '+g+' | امتناع '+x+' | جدار '+w+' / '+a.length);}
console.log(rows.join('\n'));if(process.env.DUMP)for(const [c,a] of Object.entries(out))for(const x of a)console.log('QA|'+c+'|'+x.kind+'|'+x.q+'|'+x.r);console.log('المجموع: جواب',T.a,'امتناع',T.x,'جدار',T.w);
if(process.argv[2])fs.writeFileSync(process.argv[2],JSON.stringify(out,null,1));
await b.close();srv.close();});
