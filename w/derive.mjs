import fs from 'node:fs'
import { PGlite } from '@electric-sql/pglite'
const [dir, out] = process.argv.slice(2)
const db = new PGlite(dir)
const q = async (s, p) => (await db.query(s, p)).rows
fs.mkdirSync(out, { recursive: true })
const tabs = await q("select table_name from information_schema.tables where table_schema='public' order by 1")
const schema = []
for (const t of tabs) {
  const cols = await q("select column_name||':'||data_type c from information_schema.columns where table_name=$1 order by ordinal_position", [t.table_name])
  let n = null; try { n = (await q('select count(*)::int n from "' + t.table_name + '"'))[0].n } catch {}
  schema.push({ table: t.table_name, rows: n, cols: cols.map(c => c.c) })
  console.log('TABLE', t.table_name, n, cols.map(c => c.c).join(', '))
}
fs.writeFileSync(out + '/schema.json', JSON.stringify(schema))
const nar = await q('select id,name,kunia,death_year_num,tabaqa,hadiths_count,martaba_ibn_hajar,martaba_zahabi,is_companion from narrators order by id')
fs.writeFileSync(out + '/narrators.jsonl', nar.map(r => JSON.stringify(r)).join('\n'))
console.log('narrators', nar.length)
const ch = await q('select narrator_id_array a from isnad_chains')
const pc = new Map()
for (const r of ch) { const a = r.a || []; for (let i = 0; i + 1 < a.length; i++) { const k = a[i] + '\t' + a[i + 1]; pc.set(k, (pc.get(k) || 0) + 1) } }
fs.writeFileSync(out + '/adjacency.tsv', [...pc].map(([k, v]) => k + '\t' + v).join('\n'))
console.log('chains', ch.length, 'pairs', pc.size)
const dump = async (name, sql) => {
  const rows = await q(sql)
  fs.writeFileSync(out + '/' + name + '.jsonl', rows.map(r => JSON.stringify(r)).join('\n'))
  console.log(name, rows.length)
}
await dump('narrators_full', 'select id,name,abb_name,kunia,laqab,nasab,esm_shuhra,name_normalized,death_year_num,tabaqa,tabaqa_num,hadiths_count,martaba_ibn_hajar,martaba_zahabi,is_companion,is_female,is_mobham from narrators order by id')
await dump('name_forms', 'select rawy_id,rawy_text,frequency from narrator_name_forms')
await dump('teachers', 'select rawy_id,shyoukh_id,hadiths_count from narrator_teachers')
await dump('relations', 'select first_id,second_id,relation_type,is_sheikh from narrator_relations')
await dump('relation_types', 'select id,text from narrator_relation_types')
