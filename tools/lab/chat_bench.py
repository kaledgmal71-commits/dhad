# يقيس زمن أول بايت لكل نموذج جيميناي من خادم الموقع الحي (لتمييز بطء النموذج عن مهلاتنا)
import urllib.request, json
base = open('tools/lab/probe_base.txt').read().strip()
for i in range(3):
    try:
        r = urllib.request.urlopen(base + '/api/chat?bench=1', timeout=120)
        print('BENCH', i, json.dumps(json.loads(r.read())['bench'], ensure_ascii=False))
    except Exception as e:
        print('BENCH', i, 'ERR', e)
