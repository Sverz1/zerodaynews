import { DatabaseSync } from 'node:sqlite';
import { readFileSync as read } from 'node:fs';
import assert from 'node:assert/strict';
import { createEditorialService } from './index.js';
const worker = createEditorialService({ isOwner: async () => true });
const db = new DatabaseSync(':memory:');
db.exec(read(new URL('./schema.sql', import.meta.url), 'utf8'));
const env = {
  DB: {
    prepare(q) {
      const stmt = db.prepare(q);
      let params = [];
      return {
        bind(...args) {
          params = args;
          return this;
        },
        async first() {
          return stmt.get(...params);
        },
        async all() {
          return { results: stmt.all(...params) };
        },
        async run() {
          return { meta: stmt.run(...params) };
        },
      };
    },
    async batch(qs) {
      db.exec('BEGIN');
      try {
        const results = await Promise.all(qs.map((q) => q.run()));
        db.exec('COMMIT');
        return results;
      } catch (e) {
        db.exec('ROLLBACK');
        throw e;
      }
    },
  },
};
const site = 'https://owner.invalid',
  get = (path, init) => worker.fetch(new Request(site + path, init), env);
const check = (origin = site) =>
  get('/api/refresh', { method: 'POST', headers: { Origin: origin, 'X-Edition-Check': '1' } });
const edition = async () =>
  JSON.parse((await (await get('/data.js')).text()).split('window.OBS_DATA = ')[1].trim().slice(0, -1));
const clear = () => db.exec('UPDATE newsroom SET next_allowed=0');
const groups = () =>
  db
    .prepare("SELECT json_extract(contents,'$.kind') kind,count(*) n FROM editions GROUP BY kind")
    .all();
const counts = () => db.prepare('SELECT count(*) n,count(distinct story) stories FROM editions').get();
let stage = 0;
globalThis.fetch = async (url) => {
  await new Promise((resolve) => setTimeout(resolve, 7));
  if (stage === 4 || (stage === 3 && url.includes('cyberscoop')))
    return new Response('unavailable', { status: 503 });
  let signal = url.includes('wired.com') && stage < 3;
  const title = signal ? 'Lawmakers announce a new privacy bill' : '';
  const item =
    '<item><title>' +
    (title || 'Weekly report ' + String.fromCharCode(64) + ' editorial') +
    '</title><link>https://publisher.invalid/story/test-policy-news-example/</link><description>The city council opened the library and ' +
    (stage === 2 ? 'another' : 'one') +
    ' reading room to the public.</description><pubDate>Sat, 19 Dec 2026 10:00:00 GMT</pubDate></item>';
  return new Response('<rss version="2.0"><channel>' + item + item + '</channel></rss>');
};
assert.equal((await check('https://another.invalid')).status, 403);
const base = await edition();
assert.equal(base.items.length, 0);
for (const path of [
  '/data.js',
  '/api/check',
  '/wiki/news.zip',
  '/raw/test.md',
  '/wiki/',
  '/api/refresh',
]) {
  for (const isOwner of [
    undefined,
    () => false,
    () => {
      throw Error('offline');
    },
  ]) {
    const res = await createEditorialService({ isOwner }).fetch(new Request(site + path), env);
    assert.equal(res.status, 403);
  }
}
assert.equal((await get('/api/refresh')).status, 405);
assert.equal((await get('/api/refresh', { method: 'POST', headers: { Origin: site } })).status, 403);
const [a, b] = await Promise.all([check(), check()]);
let first = await a.json();
console.log(
  first.state,
  first.added,
  first.total,
  first.backed,
  first.expected,
  first.available?.length,
  'concurrent',
  b.status,
  'coverage',
  groups(),
  counts(),
);
assert.equal(first.state, 'checked');
assert.equal(b.status, 202);
assert.equal((await check()).status, 429);
assert.equal(first.added, 1);
assert.equal(first.total, 1);
assert.equal(first.backed, 1);
for (stage = 1; stage <= 4; stage++) {
  clear();
  let result = await check(),
    r = await result.json();
  console.log(stage, r.state, r.added, counts());
  assert.equal(r.state, ['', 'checked', 'checked', 'partial', 'unavailable'][stage]);
  assert.equal(counts().n, stage === 1 ? 1 : 2);
  assert.equal((await edition()).items.length, 1);
}
assert(
  (await edition()).items.some(
    (x) => x.title === 'Lawmakers announce a new privacy bill' && x.why.includes('another'),
  ),
);
const zip = await get('/wiki/news.zip');
assert.equal(zip.status, 200);
assert.equal(new DataView(await zip.arrayBuffer()).getUint32(0, true), 0x04034b50);
const records = db.prepare('SELECT * FROM editions ORDER BY id').all();
assert.equal(records.length, 2);
assert.equal(records[0].story, records[1].story);
const files = [];
for (const record of records) {
  const filename = record.id + '-' + record.digest.slice(0, 12) + '.md';
  const page = await (await get('/wiki/?lang=en&copy=' + record.id)).text();
  assert(page.includes('download="' + filename + '">Download</a>'));
  assert(page.includes('datetime="' + record.snapshot + '"'));
  const resp = await get('/raw/' + filename);
  assert.equal(resp.status, 200);
  const md = await resp.text();
  assert(md.includes('Snapshot · ' + record.snapshot));
  assert(md.includes(JSON.parse(record.contents).snippet));
  files.push(md);
}
assert.notEqual(files[0], files[1]);
assert.equal((await get('/raw/missing.md')).status, 404);
assert.equal((await (await get('/api/check')).json()).state, 'unavailable');
for (const url of ['/wiki/?lang=it', '/index.md', '/log.md', '/schema.md', '/wiki/wired.md']) {
  assert.equal((await get(url)).status, 200);
}
db.exec("UPDATE editions SET contents='{}' WHERE id=1");
assert.equal((await get('/wiki/news.zip')).status, 503);
assert.equal((await get('/raw/1-' + records[0].digest.slice(0, 12) + '.md')).status, 503);
// A historical import must never acquire the time of its later download.
db.exec('DELETE FROM checks; DELETE FROM editions; DELETE FROM newsroom;');
stage = 4;
const imported = createEditorialService({
  isOwner: async () => true,
  history: [
    {
      id: 'sample',
      source: 'wired',
      title: 'The new library opens',
      added: 1700000000,
      why: 'The public reading room is now open on Saturdays.',
    },
  ],
});
const seed = await imported.fetch(
  new Request(site + '/api/refresh', {
    method: 'POST',
    headers: { Origin: site, 'X-Edition-Check': '1' },
  }),
  env,
);
assert.equal((await seed.json()).state, 'unavailable');
const record = db.prepare('SELECT * FROM editions').get();
assert.equal(record.snapshot, null);
assert.equal(JSON.parse(record.contents).kind, 'summary');
const page = await (await get('/wiki/?lang=en')).text();
assert(page.includes('Snapshot · Time unavailable'));
assert.equal((await edition()).items.length, 1);
console.log(
  'PASS authorization, concurrency, cooldown, deduplication, versions, removal, outages, Download, Snapshot, integrity, ZIP',
);
