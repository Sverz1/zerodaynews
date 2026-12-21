const headers = {
  'Cache-Control': 'private, no-store',
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'no-referrer',
};
function reply(obj, status = 200) {
  return Response.json(obj, { status, headers });
}
function plain(data, type = 'text/plain; charset=utf-8', extra = {}) {
  return new Response(data, { headers: { ...headers, 'Content-Type': type, ...extra } });
}
const sql = (db, query, ...values) => db.prepare(query).bind(...values);
const encode = (s) => new TextEncoder().encode(s);
const digest = async (s) =>
  Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', encode(s))), (n) =>
    n.toString(16).padStart(2, '0'),
  ).join('');
const versionName = (row) => row.id + '-' + row.digest.slice(0, 12) + '.md';

export { plain, reply, sql, encode, digest, versionName };
