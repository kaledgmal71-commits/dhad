import csv, sys, collections, re
csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], encoding='utf8'), delimiter='\t'))
print('rows', len(rows)); print('cols', list(rows[0].keys()))
for k in ('language','subcorpus','status','uncorrected_OCR'):
    print(k, collections.Counter(r[k] for r in rows).most_common(8))
tg = collections.Counter()
for r in rows:
    for t in re.split(r'[\s,;:]+', r.get('tags','')): 
        if t: tg[t] += 1
print('TAGS', tg.most_common(70))
for r in rows[3000:3006]: print({k: r[k][:80] for k in ('version_uri','date','title_ar','tags','char_length','local_path','status')})
tot = sum(int(r['char_length'] or 0) for r in rows if r['language']=='ara'); print('total chars ara', tot/1e9, 'G')
b = collections.Counter()
for r in rows:
    try: b[int(r['date'])//100] += int(r['char_length'] or 0)
    except: pass
print('chars by century (hijri/100)', sorted((k, round(v/1e6)) for k, v in b.items()))
