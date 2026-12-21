import { reply, plain, sql } from './support.js';
import { feeds, loadPaper, docs, latest, compose, archiveBase, archiveBatch } from './edition.js';
import { wiki } from './wiki.js';

// Start from an empty edition. D1 is the only persistent article store.
const baseEdition = () => ({
  items: [],
  generatedAt: null,
  sources: Object.entries(feeds).map(([id, f]) => ({ id, name: f.name, site: f.host })),
});
const currentState = (db) => db.prepare('SELECT * FROM newsroom WHERE singleton=1').first();
function decodeState(state) {
  if (!state) return { state: 'idle' };
  if (state.lease_until > Date.now()) return { state: 'busy', job: state.job };
  if (!state.outcome) return { state: 'timeout', job: state.job };
  return JSON.parse(state.outcome);
}
async function refresh(db, history) {
  const job = crypto.randomUUID(),
    now = Date.now();
  // One conditional statement owns both the cross-isolate lease and cooldown.
  const claim = await sql(
    db,
    'INSERT INTO newsroom(singleton,job,lease_until,next_allowed) VALUES(1,?,?,?) ON CONFLICT(singleton) DO UPDATE SET job=excluded.job,lease_until=excluded.lease_until,next_allowed=excluded.next_allowed,outcome=NULL WHERE newsroom.lease_until<=? AND newsroom.next_allowed<=? RETURNING job',
    job,
    now + 35000,
    now + 5000,
    now,
    now,
  ).first();
  if (!claim) {
    const active = decodeState(await currentState(db));
    return active.state === 'busy' ? reply(active, 202) : reply({ state: 'cooldown' }, 429);
  }
  let outcome = { job, state: 'error' },
    status = 503;
  try {
    await archiveBase(db, job, { items: history });
    const names = Object.keys(feeds).filter((k) => feeds[k].url);
    const results = await Promise.allSettled(names.map((name) => loadPaper(name)));
    const checked = new Date().toISOString();
    const available = names.filter((k, i) => results[i].status === 'fulfilled');
    const eligible = results.flatMap((r) => (r.status === 'fulfilled' ? r.value.rows : []));
    const stats = {
      checked,
      available,
      expected: names.length,
      eligible: eligible.length,
      counts: Object.fromEntries(
        names.map((k, i) => [
          k,
          results[i].status === 'fulfilled'
            ? { read: results[i].value.valid, eligible: results[i].value.rows.length }
            : null,
        ]),
      ),
    };
    if (!available.length) {
      outcome = { job, state: 'unavailable', ...stats };
    } else {
      const data = baseEdition(),
        before = await latest(db);
      const old = new Set(compose(baseEdition(), before).items.map((r) => r.id));
      const captures = Object.fromEntries(names.map((k, i) => [k, results[i].value?.captured]));
      const put = await docs(data, before, eligible, checked, captures);
      await archiveBatch(db, job, put);
      const rows = await latest(db);
      const edition = compose(data, rows);
      const ids = new Set(edition.items.map((r) => r.id));
      if ([...old].some((id) => !ids.has(id))) throw Error('incomplete');
      if (put.length) {
        const saved = new Set(
          (await db.prepare('SELECT story,digest FROM editions').all()).results.map(
            (r) => r.story + '|' + r.digest,
          ),
        );
        if (!put.every((row) => ids.has(row.story) && saved.has(row.story + '|' + row.sha)))
          throw Error('verification');
      }
      const added = [...ids].filter((k) => !old.has(k)).length;
      outcome = {
        job,
        state: available.length === names.length ? 'checked' : 'partial',
        ...stats,
        added,
        issued: edition.generatedAt,
        total: ids.size,
        backed: rows.length,
      };
      status = 200;
    }
  } catch {
    outcome = { job, state: 'error', checked: new Date().toISOString() };
  }
  const report = JSON.stringify(outcome);
  const batch = await db.batch([
    sql(
      db,
      'INSERT INTO checks(job,checked,report) SELECT ?,?,? WHERE EXISTS(SELECT 1 FROM newsroom WHERE singleton=1 AND job=?)',
      job,
      outcome.checked,
      report,
      job,
    ),
    sql(db, 'UPDATE newsroom SET lease_until=0,outcome=? WHERE singleton=1 AND job=?', report, job),
  ]);
  if (!batch[1].meta.changes) return reply({ state: 'superseded' }, 409);
  return reply(outcome, status);
}
// The caller supplies its trusted server-side identity check. There is no
// browser credential, public write path or bundled history in this package.
export function createEditorialService({ isOwner, history = [] } = {}) {
  async function fetch(request, env) {
    let authorized = false;
    try {
      authorized = (await isOwner?.(request, env)) === true;
    } catch {}
    if (!authorized) return reply({ state: 'denied' }, 403);
    const u = new URL(request.url),
      path = u.pathname,
      db = env.DB;
    if (path === '/api/refresh') {
      if (request.method !== 'POST') return reply({ state: 'method' }, 405);
      const origin = request.headers.get('Origin');
      const site = request.headers.get('Sec-Fetch-Site');
      if (
        origin !== u.origin ||
        (site && site !== 'same-origin') ||
        request.headers.get('X-Edition-Check') !== '1' ||
        u.search ||
        (request.headers.get('Content-Length') || '0') !== '0' ||
        request.headers.has('Transfer-Encoding') ||
        (request.body && (await request.body.getReader().read()).value?.length)
      )
        return reply({ state: 'denied' }, 403);
      try {
        return await refresh(db, history);
      } catch {
        return reply({ state: 'error' }, 503);
      }
    }
    if (!['GET', 'HEAD'].includes(request.method)) return new Response(null, { status: 405 });
    try {
      if (path === '/api/check') return reply(decodeState(await currentState(db)));
      if (path === '/data.js') {
        const data = compose(baseEdition(), await latest(db));
        return plain(
          'window.OBS_DATA = ' + JSON.stringify(data) + ';\n',
          'text/javascript; charset=utf-8',
        );
      }
      if (path === '/wiki') return Response.redirect(u.origin + '/wiki/', 302);
      if (
        path.startsWith('/wiki/') ||
        path.startsWith('/raw/') ||
        ['/index.md', '/schema.md', '/log.md'].includes(path)
      )
        return await wiki(path, u, db);
      return new Response(null, { status: 404 });
    } catch {
      return reply({ state: 'unavailable' }, 503);
    }
  }
  return { fetch };
}
