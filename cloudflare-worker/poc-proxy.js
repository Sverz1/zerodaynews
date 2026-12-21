// 0DayNews PoC proxy: random public paths, per-IP rate limit, hidden R2 bucket.
const PATH_RE = /^\/p\/([a-f0-9]{32})(\.zip|\.md)$/;

async function clientHash(request) {
  const ip = request.headers.get('CF-Connecting-IP') || 'unknown';
  const ua = request.headers.get('User-Agent') || '';
  const bytes = new TextEncoder().encode(ip + '|' + ua);
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map(b => b.toString(16).padStart(2, '0')).join('');
}

async function rateLimit(request, env) {
  const limit = Math.max(1, Number(env.RATE_LIMIT_MAX || 30));
  const windowSec = Math.max(10, Number(env.RATE_LIMIT_WINDOW || 60));
  const now = Math.floor(Date.now() / 1000);
  const bucket = Math.floor(now / windowSec);
  const hash = await clientHash(request);
  const retryAfter = windowSec - (now % windowSec);
  if (env.RATE_LIMIT_KV) {
    const key = `rl:${hash}:${bucket}`;
    const current = Number(await env.RATE_LIMIT_KV.get(key) || 0);
    if (current >= limit) return { ok: false, remaining: 0, retryAfter };
    await env.RATE_LIMIT_KV.put(key, String(current + 1), { expirationTtl: windowSec * 2 });
    return { ok: true, remaining: Math.max(0, limit - current - 1), retryAfter };
  }
  const cache = caches.default;
  const cacheKey = new Request(`https://0daynews-rate.internal/${hash}/${bucket}`, { method: 'GET' });
  const hit = await cache.match(cacheKey);
  const current = hit ? Number(await hit.text() || 0) : 0;
  if (current >= limit) return { ok: false, remaining: 0, retryAfter };
  await cache.put(cacheKey, new Response(String(current + 1), {
    headers: { 'Cache-Control': `max-age=${windowSec * 2}` }
  }));
  return { ok: true, remaining: Math.max(0, limit - current - 1), retryAfter };
}

function textResponse(status, body, headers = {}) {
  return new Response(body, {
    status,
    headers: {
      'Content-Type': 'text/plain; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      'X-Robots-Tag': 'noindex, nofollow',
      ...headers
    }
  });
}

export default {
  async fetch(request, env) {
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return textResponse(405, 'Method Not Allowed', { Allow: 'GET, HEAD' });
    }
    const url = new URL(request.url);
    const match = url.pathname.match(PATH_RE);
    if (!match) return textResponse(404, 'Not Found');
    const rl = await rateLimit(request, env);
    const rlHeaders = {
      'X-RateLimit-Limit': String(env.RATE_LIMIT_MAX || 30),
      'X-RateLimit-Remaining': String(rl.remaining),
    };
    if (!rl.ok) {
      return textResponse(429, 'Too Many Requests', { ...rlHeaders, 'Retry-After': String(rl.retryAfter) });
    }
    const key = 'p/' + match[1] + match[2];
    const object = await env.POCS.get(key);
    if (!object) return textResponse(404, 'Not Found', rlHeaders);
    const filename = `0daynews-${match[1].slice(0, 12)}${match[2]}`;
    const headers = {
      'Content-Type': object.httpMetadata?.contentType || (match[2] === '.zip' ? 'application/zip' : 'text/markdown; charset=utf-8'),
      'Content-Disposition': `attachment; filename="${filename}"`,
      'Cache-Control': 'public, max-age=31536000, immutable',
      'X-Content-Type-Options': 'nosniff',
      'X-Robots-Tag': 'noindex, nofollow',
      'Referrer-Policy': 'no-referrer',
      'ETag': object.httpEtag,
      ...rlHeaders,
    };
    if (request.method === 'HEAD') return new Response(null, { status: 200, headers });
    return new Response(object.body, { status: 200, headers });
  }
};
