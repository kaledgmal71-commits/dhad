#!/bin/bash
# يحفظ مخرجات العامل في فرع builder-results بإعادة محاولة صريحة؛ يفشل علنًا إن لم يُدفع (لا ابتلاع للخطأ)
cd out || exit 1
git config user.name nawa-agent; git config user.email nawa-agent@users.noreply.github.com
git add agent
if git diff --cached --quiet; then echo "لا جديد للحفظ"; exit 0; fi
git commit -q -m "${1:-agent: مخرجات}"
for i in 1 2 3 4 5; do
  if git pull -q --rebase origin builder-results && git push -q origin HEAD:builder-results; then echo "تم الحفظ (محاولة $i)"; exit 0; fi
  echo "تعذّر الدفع، إعادة بعد $((i*4)) ث"; git rebase --abort 2>/dev/null; sleep $((i*4))
done
echo "فشل الحفظ بعد 5 محاولات"; exit 1
