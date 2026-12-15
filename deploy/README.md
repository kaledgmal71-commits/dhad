# النشر الآمن (ملزم)

لا `gitSource` أبدًا (سبّب انقطاعًا ٢٠٢٦-١١-٠٦). الطريقة الوحيدة: ملفات bootstrap مثبّتة على كوميت.

## الخطوات
1. `git push` ثم خذ SHA الكامل: `git rev-parse HEAD`.
2. **لا تكتب أرقامًا بيدك:** شغّل `node deploy/request.js` فيطبع جسم الطلب كاملًا (SHA وsha1 والأحجام محسوبة من الملفات، ويرفض إن لم يكن الإيداع مدفوعًا) وانسخه كما هو إلى `create_deployment`. (خطأ نسخ يدوي لمرجع `api/run.js` رفض نشرًا في ٢٠٢٦-١٢-١٥ وسبّب هذا السكربت.)
   `create_deployment` (بلا target فيكون معاينة) بسبعة ملفات (**ملفا `api/chat.js` و`api/agent.js` إلزاميان**؛ حذفهما يقتل الشات العام ويعطي 404 على `/api/chat`، وقد حدث ذلك في ٢٠٢٦-١٢-١٣ من ٠٨:١٧ إلى ١٩:٥٤ بتوقيت القاهرة):
   - `build.js` = deploy/build.js.tpl بعد استبدال __SHA__
   - `package.json` = deploy/package.json
   - `vercel.json` و `api/keepalive.js` و `api/run.js` من المستودع نفسه. ما لم يتغير منها يُمرَّر بالمرجع بدل النص:
     `{"file":"vercel.json","sha":"8b80a6e4d2507cf96fd2485802c7f4243db0761e","size":71}`
     `{"file":"api/keepalive.js","sha":"a3c9da3a8ea94aca0c30ecd4acbab00045c5805e","size":842}`
     `{"file":"api/run.js","sha":"833d00c3f4ab2aa6882dca8b86418dfaf8be5bbf","size":7787}`
     `{"file":"api/chat.js","sha":"9b1d9ccf617efaa3ddf485d91bf485f0ecf2fe74","size":15757}`
     `{"file":"api/agent.js","sha":"9d0d471d3f4c93a0e4ac6aca0f0cdd42810dea94","size":2938}`
     (المراجع أعلاه للنسخ الحالية؛ إن تغيّر `api/chat.js` أو `api/agent.js` فأرسل نصه كاملًا بدل المرجع، وحدّث الرقمين هنا)
     (تحقّق قبل ذلك أن `sha1sum` للملف المحلي يطابق؛ إن اختلف أرسل نصه)
   - المشروع: prj_zExJcvI2MQo901ZOlMDYarG8Uamv، الفريق: team_irAMYHwSlKC9kMWjFYW5bZTQ
3. انتظر READY (~٤٠ ثانية)، ثم افحص على رابط المعاينة: **/api/chat?check=1 (يجب 200 و ok:true، وإلا فلا alias)** و /api/run و /api/keepalive و /nawa/ و /learn/ و /nawa/explain/ وصفحة من ضاد.
4. `assign_alias` للنطاق dhad-lang-beta.vercel.app على المعاينة (لا `request_promote` للمعاينات).
5. أعد الفحص على النطاق الحي و `get_runtime_errors`. احتفظ بمعرّف الإصدار السابق للتراجع الفوري بـ `request_rollback`.

## قبل الخطوة ١
`node build.js && node site/pages.gen.js && for f in tests/*.test.js; do node $f; done` ثم `node tools/shots.js <مجلد>` وانظر إلى الصور.
