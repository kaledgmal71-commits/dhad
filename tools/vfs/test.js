// يختبر في متصفح حقيقي: sql.js-httpvfs + FTS5 (محتوى فارغ، detail=none) + bm25 + فك ضغط zlib، على قاعدة تُخدَّم بطلبات Range.
const { chromium } = require('playwright'); const http = require('http'), fs = require('fs'), path = require('path');
const dir = process.argv[2];
const srv = http.createServer((q, r) => {
  const f = path.join(dir, decodeURIComponent(q.url.split('?')[0])); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  const st = fs.statSync(f), mime = f.endsWith('.js') ? 'text/javascript' : f.endsWith('.wasm') ? 'application/wasm' : f.endsWith('.html') ? 'text/html' : 'application/octet-stream';
  const h = { 'Access-Control-Allow-Origin': '*', 'Accept-Ranges': 'bytes', 'Content-Type': mime };
  const m = /bytes=(\d*)-(\d*)/.exec(q.headers.range || '');
  if (m) { const s = m[1] ? +m[1] : 0, e = m[2] ? Math.min(+m[2], st.size - 1) : st.size - 1; r.writeHead(206, { ...h, 'Content-Range': `bytes ${s}-${e}/${st.size}`, 'Content-Length': e - s + 1 }); fs.createReadStream(f, { start: s, end: e }).pipe(r); }
  else { r.writeHead(200, { ...h, 'Content-Length': st.size }); fs.createReadStream(f).pipe(r); }
});
srv.listen(0, async () => {
  const port = srv.address().port, b = await chromium.launch(), p = await b.newPage();
  p.on('console', m => console.log('console:', m.text().slice(0, 200))); p.on('pageerror', e => console.log('pageerror:', e.message));
  await p.goto(`http://localhost:${port}/index.html`);
  const res = await p.evaluate(async (port) => {
    const w = await NawaVfsLib.createDbWorker([{ from: 'inline', config: { serverMode: 'full', requestChunkSize: 4096, url: `http://localhost:${port}/t.db` } }], `http://localhost:${port}/sqlite.worker.js`, `http://localhost:${port}/sql-wasm.wasm`);
    const r = await w.db.query(`SELECT rowid, bm25(f) AS s FROM f WHERE f MATCH ? ORDER BY bm25(f) LIMIT 3`, ['"نواقض" OR "وضوء"']);
    const rows = [];
    for (const x of r) { const c = await w.db.query('SELECT txt FROM chunks WHERE id=?', [x.rowid]); const bytes = c[0].txt; const ds = new DecompressionStream('deflate'); const t = await new Response(new Blob([bytes]).stream().pipeThrough(ds)).text(); rows.push([x.rowid, x.s, t.slice(0, 50)]); }
    return { rows, bytes: await w.worker.bytesRead };
  }, port);
  console.log('RESULT', JSON.stringify(res));
  const ok = res.rows.length >= 1 && /وضوء|نواقض/.test(res.rows[0][2]);
  await b.close(); srv.close(); process.exit(ok ? 0 : 1);
});
