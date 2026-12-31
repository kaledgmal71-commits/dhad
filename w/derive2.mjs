// Second derivation from the Jami database: numbers-only indexes for Miyar (compact) and full tables
// for NAWA's training (private). Usage: node derive2.mjs <pgdata> <outdir>
import fs from "node:fs";
import zlib from "node:zlib";
import { PGlite } from "@electric-sql/pglite";
import { verdict } from "./verdict.mjs";

const [dir, out] = process.argv.slice(2);
const db = new PGlite(dir);
const q = async (s, p) => (await db.query(s, p)).rows;
fs.mkdirSync(out + "/compact", { recursive: true });
fs.mkdirSync(out + "/full", { recursive: true });

const gz = (path, obj) => {
  const buf = zlib.gzipSync(Buffer.from(JSON.stringify(obj)), { level: 9 });
  fs.writeFileSync(path, buf);
  return buf.length;
};
// Columnar: {n, f: [fields], d: {field: [values]}}; far smaller than row objects once gzipped.
const columnar = (rows, fields) => ({
  n: rows.length,
  f: fields,
  d: Object.fromEntries(fields.map((f) => [f, rows.map((r) => r[f] ?? null)])),
});
const stat = {};
const compact = async (name, parts) => {
  const o = {};
  for (const [k, { sql, fields, map }] of Object.entries(parts)) {
    let rows = await q(sql);
    if (map) rows = rows.map(map);
    o[k] = columnar(rows, fields);
    console.log(name, k, rows.length);
  }
  stat[name] = gz(`${out}/compact/${name}.json.gz`, o);
};
const full = async (name, sql) => {
  const rows = await q(sql);
  const buf = zlib.gzipSync(Buffer.from(rows.map((r) => JSON.stringify(r)).join("\n")), { level: 6 });
  fs.writeFileSync(`${out}/full/${name}.jsonl.gz`, buf);
  console.log("full", name, rows.length, buf.length);
};

// ---- compact (no hadith or scholar text; classes and numbers only) ----
await compact("print", {
  hn: { sql: "select main_id,book_id,scheme,number from hadith_numbers", fields: ["main_id", "book_id", "scheme", "number"] },
  toc: {
    sql: "select main_id,book_id,part_num,page_num,tarqeem_harf,tarqeem_matboa1,tarqeem_matboa2,mosanef_id from hadith_toc where main_id is not null",
    fields: ["main_id", "book_id", "part_num", "page_num", "tarqeem_harf", "tarqeem_matboa1", "tarqeem_matboa2", "mosanef_id"],
  },
  books: {
    sql: "select id,title,author_id,takhrij_book,print1_edition,print2_edition,part_page_edition from books",
    fields: ["id", "title", "author_id", "takhrij_book", "print1_edition", "print2_edition", "part_page_edition"],
  },
  authors: { sql: "select id,name,short_name,death_date from authors", fields: ["id", "name", "short_name", "death_date"] },
});
await compact("groups", {
  gm: { sql: "select hadith_main_id,group_id,book_id from hadith_group_matn", fields: ["hadith_main_id", "group_id", "book_id"] },
  tk: {
    sql: "select hadith_id,group_id,book_id,pivot_id,matn_length,is_story from takhrij",
    fields: ["hadith_id", "group_id", "book_id", "pivot_id", "matn_length", "is_story"],
    map: (r) => ({ ...r, is_story: r.is_story ? 1 : 0 }),
  },
  labels: { sql: "select id,phrase from matn_comparison_labels", fields: ["id", "phrase"] },
});
await compact("judgments", {
  sci: { sql: "select id,name from hadith_judgment_scientists", fields: ["id", "name"] },
  jd: {
    sql: "select id,hadith_id,scientist_id,say_text from hadith_judgments",
    fields: ["id", "hadith_id", "scientist_id", "v"],
    map: (r) => ({ id: r.id, hadith_id: r.hadith_id, scientist_id: r.scientist_id, v: verdict(r.say_text) }),
  },
  dorar: {
    sql: "select book_id,number,muhaddith,hukm from dorar_rulings",
    fields: ["book_id", "number", "muhaddith", "v"],
    map: (r) => ({ book_id: r.book_id, number: r.number, muhaddith: r.muhaddith, v: verdict(r.hukm) }),
  },
});
await compact("narrators2", {
  nb: { sql: "select narrator_id,book_id from narrator_books", fields: ["narrator_id", "book_id"] },
  places: {
    sql: "select id,birth_city,death_city,living_city,journey_city,death_year_num from narrators",
    fields: ["id", "birth_city", "death_city", "living_city", "journey_city", "death_year_num"],
  },
});

// ---- full tables (private; training data for NAWA) ----
await full("hadith_judgments", "select * from hadith_judgments");
await full("hadith_judgment_scientists", "select * from hadith_judgment_scientists");
await full("dorar_rulings", "select * from dorar_rulings");
await full("narrator_criticism", "select * from narrator_criticism");
await full("takhrij", "select * from takhrij");
await full("hadith_group_matn", "select * from hadith_group_matn");
await full("matn_comparison_labels", "select * from matn_comparison_labels");
await full("hadith_compound_matn", "select * from hadith_compound_matn");
await full("ilal_entries", "select * from ilal_entries");
await full("ilal_ilal", "select * from ilal_ilal");
await full("ilal_takhrij", "select * from ilal_takhrij");
await full("ilal_refs", "select * from ilal_refs");
await full("ilal_companions", "select * from ilal_companions");
await full("books", "select * from books");
await full("authors", "select * from authors");
await full("hadith_numbers", "select * from hadith_numbers");
await full("hadith_toc_meta", "select main_id,book_id,part_num,page_num,tarqeem_harf,tarqeem_matboa1,tarqeem_matboa2,mosanef_id,books_takhrij,tarf from hadith_toc where main_id is not null");
fs.writeFileSync(out + "/compact/STATS.json", JSON.stringify(stat));
console.log("compact sizes", stat);
