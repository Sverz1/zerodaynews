import sax from 'sax';
import { sql, digest, versionName } from './support.js';

// Only public RSS endpoints. Entries without an endpoint are for approved imports.
const feeds = {
  agendadigitale: {
    name: 'Agenda Digitale Sicurezza',
    host: 'agendadigitale.eu',
    url: 'https://www.agendadigitale.eu/sicurezza/feed/',
  },
  bleeping_gnews: {
    name: 'BleepingComputer',
    host: 'bleepingcomputer.com',
  },
  cyberscoop: {
    name: 'CyberScoop',
    host: 'cyberscoop.com',
    url: 'https://cyberscoop.com/feed/',
  },
  cybersecurity360: {
    name: 'Cybersecurity360',
    host: 'cybersecurity360.it',
    url: 'https://www.cybersecurity360.it/feed/',
  },
  darkreading: {
    name: 'Dark Reading',
    host: 'darkreading.com',
    url: 'https://www.darkreading.com/rss.xml',
  },
  hackread: {
    name: 'Hackread',
    host: 'hackread.com',
    url: 'https://hackread.com/feed/',
  },
  helpnet: {
    name: 'Help Net Security',
    host: 'helpnetsecurity.com',
    url: 'https://www.helpnetsecurity.com/feed/',
  },
  infosecuritymag: {
    name: 'Infosecurity Magazine',
    host: 'infosecurity-magazine.com',
    url: 'https://www.infosecurity-magazine.com/rss/news/',
  },
  krebsonsecurity: {
    name: 'KrebsOnSecurity',
    host: 'krebsonsecurity.com',
    url: 'https://krebsonsecurity.com/feed/',
  },
  malwarebytes: {
    name: 'Malwarebytes Labs',
    host: 'malwarebytes.com',
    url: 'https://www.malwarebytes.com/blog/feed/index.xml',
  },
  record: {
    name: 'The Record',
    host: 'therecord.media',
    url: 'https://therecord.media/feed',
  },
  securityaffairs: {
    name: 'Security Affairs',
    host: 'securityaffairs.com',
    url: 'https://securityaffairs.com/feed',
  },
  securityweek_gnews: {
    name: 'SecurityWeek',
    host: 'securityweek.com',
  },
  thecyberexpress: {
    name: 'The Cyber Express',
    host: 'thecyberexpress.com',
    url: 'https://thecyberexpress.com/feed/',
  },
  theregister: {
    name: 'The Register',
    host: 'theregister.com',
    url: 'https://api.theregister.com/api/v1/article?orderBy=published&site_id=2&remapper=rss&query=tag:security',
  },
  thn: {
    name: 'The Hacker News',
    host: 'thehackernews.com',
    url: 'https://feeds.feedburner.com/TheHackersNews',
  },
  welivesecurity: {
    name: 'ESET WeLiveSecurity',
    host: 'welivesecurity.com',
    url: 'https://www.welivesecurity.com/en/rss/feed/',
  },
  wired: {
    name: 'Wired Security',
    host: 'wired.com',
    url: 'https://www.wired.com/feed/category/security/latest/rss',
  },
};
const exclude =
  /https?:|www\.|@|\d{6,}|[<>{}=\\\x60]|(?:\d+\.){3}\d+|\b(CVE|PoC|github|exploit\w*|hacks?|vulnerab\w+|hack(er|ers|ing)|how|tools?|script\w*|code|malware|breach\w*|phishing|fraud|ransom\w+|credentials?|decryption|spyware|targets?|attack\w*|patch\w*|passwords?|secrets?|trojan|bug\w*|worm|guide|payload\w*|tokens?|bypass\w*|zero.day|leak\w*|flaws?|campaign|APT\d+|intrusion\w*|api|data dump|shell|command|sudo|cookie|download|gitlab|github|gist|pastebin|dll|honeypot)\b/i;
const clean = (s) => (s || '').normalize('NFC').replace(/\s+/g, ' ').trim();
function original(source, value) {
  try {
    const url = new URL(value);
    if (
      url.protocol !== 'https:' ||
      url.hostname.replace(/^www\./, '') !== feeds[source].host ||
      url.port ||
      url.username ||
      url.password ||
      url.search ||
      url.hash
    )
      return '';
    if (
      !/^\/(?:[a-z0-9_-]+\/){0,6}[a-z0-9][a-z0-9-]{12,}(?:\.html?)?\/?$/i.test(url.pathname) ||
      exclude.test(url.pathname.replaceAll('-', ' '))
    )
      return '';
    return url.href;
  } catch {
    return '';
  }
}
function textOnly(s) {
  const txt = clean(s)
    .replace(/<(?:\/)?(?:p|b|strong|em|i|br|span)\s*\/?>/gi, ' ')
    .replace(/&(?:amp|nbsp);/gi, ' ')
    .replace(/&#(?:8217|39);/g, "'");
  return exclude.test(txt) || /\w+\.(net|org|io|com|exe|sh)\b/i.test(txt) ? '' : clean(txt);
}
function extractRss(xml, source, now) {
  if (!Object.hasOwn(feeds, source) || xml.length > 2000000 || /<!DOCTYPE|<!ENTITY/i.test(xml))
    throw Error('feed');
  // Never read article pages, attachments, embedded HTML, or full-text fields.
  const parser = sax.parser(true, { lowercase: false, strictEntities: true }),
    rows = [];
  let row,
    field = '',
    depth = 0,
    level = 0,
    valid = 0;
  parser.onopentag = (tag) => {
    if (++depth > 40) throw Error('depth');
    const key = tag.name.toLowerCase();
    if ((key === 'item' || key === 'entry') && !row) {
      row = {};
      level = depth;
    }
    if (
      row &&
      depth === level + 1 &&
      ['title', 'pubdate', 'link', 'description', 'summary', 'published', 'updated'].includes(key)
    ) {
      field = key;
      row[field] = key === 'link' ? tag.attributes.href || '' : '';
    }
  };
  parser.ontext = parser.oncdata = (s) => {
    if (field && depth === level + 1 && row[field].length < 3500) row[field] += s.slice(0, 3500);
  };
  parser.onclosetag = (tag) => {
    if (row && depth === level && ['item', 'entry'].includes(tag.toLowerCase())) {
      const ms = Date.parse(row.pubdate || row.published || row.updated),
        title = textOnly(row.title);
      if (Number.isFinite(ms) && ms <= now + 300000 && ms > 0 && row.title) {
        valid++;
        if (title && title.length <= 190 && reporting(title)) {
          const words = textOnly(row.description || row.summary)
            .split(' ')
            .filter(Boolean);
          // A short, explicitly partial excerpt only. Never copy a complete article.
          const snippet =
            words.length >= 5 && reporting(words.join(' '))
              ? words.slice(0, Math.min(18, words.length - 1)).join(' ') + '…'
              : '';
          const url = original(source, row.link);
          rows.push({
            source,
            title,
            added: Math.floor(ms / 1000),
            url,
            snippet,
            kind: snippet ? 'excerpt' : 'metadata',
          });
        }
      }
      row = null;
    }
    if (depth === level + 1) field = '';
    depth--;
  };
  parser.write(xml).close();
  if (!valid) throw Error('format');
  return { rows, valid };
}
async function loadPaper(source) {
  const controller = new AbortController(),
    timeout = setTimeout(() => controller.abort(), 11500);
  try {
    const res = await fetch(feeds[source].url, {
      redirect: 'manual',
      signal: controller.signal,
      headers: {
        Accept: 'application/rss+xml, application/xml, text/xml',
        'Cache-Control': 'no-cache',
        'Accept-Encoding': 'identity',
      },
    });
    if (res.status !== 200 || !res.body) throw Error('unavailable');
    const input = res.body.getReader(),
      dec = new TextDecoder('utf-8', { fatal: true });
    let xml = '',
      n = 0;
    for (;;) {
      const { done, value } = await input.read();
      if (done) break;
      if ((n += value.byteLength) > 2000000) {
        await input.cancel();
        throw Error('limit');
      }
      xml += dec.decode(value, { stream: true });
    }
    const captured = new Date().toISOString();
    return { ...extractRss(xml + dec.decode(), source, Date.now()), captured };
  } finally {
    clearTimeout(timeout);
  }
}
function identity(r) {
  return r.source + '|' + clean(r.title).toLowerCase();
}
async function docs(base, existing, received, stamp, captures) {
  const titles = new Map(),
    urls = new Map(),
    candidates = new Map();
  for (const row of [...base.items, ...existing]) {
    if (!Object.hasOwn(feeds, row.source)) continue;
    const id = row.id || row.story;
    titles.set(identity(row), id);
    const link = original(row.source, row.url);
    if (link) urls.set(link, id);
  }
  for (const row of received) {
    const same = urls.get(row.url) || titles.get(identity(row));
    const story = same || 'ed' + (await digest(row.url || identity(row))).slice(0, 16);
    const prev = existing.find((r) => r.story === story);
    if (!row.snippet && prev?.snippet && row.title === prev.title) continue;
    const info = { story, ...row, theme: section(row.title) };
    if (row.url) urls.set(row.url, story);
    titles.set(identity(row), story);
    const body = JSON.stringify(info);
    candidates.set(story, {
      story,
      body,
      sha: await digest(body),
      acquired: stamp,
      snapshot: captures[row.source],
    });
  }
  return [...candidates.values()];
}
async function latest(db) {
  const rows = await db
    .prepare(
      'SELECT e.* FROM editions e JOIN (SELECT story,max(id) id FROM editions GROUP BY story) c ON e.id=c.id ORDER BY e.id DESC',
    )
    .all();
  return rows.results.map((r) => ({
    ...JSON.parse(r.contents),
    saved: r.acquired,
    version: r.id,
    snapshot: r.snapshot,
    file: versionName(r),
  }));
}
function compose(base, rows) {
  const map = new Map(base.items.map((r) => [r.id, r]));
  let stamp = base.generatedAt;
  for (const r of rows) {
    if (!Object.hasOwn(feeds, r.source)) continue;
    const current = map.get(r.story);
    if (current)
      current.editorialCopy = {
        saved: r.saved,
        version: r.version,
        kind: r.kind,
        snapshot: r.snapshot,
        file: r.file,
      };
    else {
      const row = {
        id: r.story,
        title: r.title,
        added: r.added,
        date: new Date(r.added * 1000).toISOString().slice(0, 10),
        url: r.url,
        source: r.source,
        why: r.snippet,
        why_en: r.snippet,
        story: null,
        cat: r.theme === 'policy' ? 'policy' : 'altro',
        cats: [r.theme === 'policy' ? 'policy' : 'altro'],
        genre: 'media',
        refs: [],
        fixes: [],
        cve: [],
        hot: false,
        scartata: false,
        editorialCopy: {
          saved: r.saved,
          version: r.version,
          kind: r.kind,
          snapshot: r.snapshot,
          file: r.file,
        },
      };
      base.items.push(row);
      map.set(row.id, row);
    }
    if (!r.historical && (!stamp || Date.parse(r.saved) > Date.parse(stamp))) stamp = r.saved;
  }
  if (rows.length) {
    base.items.sort((a, b) => b.added - a.added);
    base.generatedAt = stamp;
    base.generatedLabel = stamp;
    base.newest = base.items[0].added;
  }
  return base;
}

// Approved copies use only the newsroom's editorial fields, never attachments.
function section(title) {
  if (
    /\b(privacy|legal|laws?|congress|election\w*|government|regulat\w*|policy|court|legge|govern\w*|parlament\w*|garante|diritti|GDPR)\b/i.test(
      title,
    )
  )
    return 'policy';
  if (
    /\b(company|companies|business|industry|investment|workforce|executive|societ\w*|imprese|lavor\w*|azienda|mercato|fondi)\b/i.test(
      title,
    )
  )
    return 'industry';
  return 'news';
}
function reporting(s) {
  const txt = clean(s).replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g, '');
  if (
    /https?:|www\.|@|\d{6,}|[<>{}=\\\x60]|(?:\d+\.){3}\d+|\w+\.(net|org|io|com|exe|sh)\b|\b(CVE|PoC|github|exploit\w*|how to|tutorial|proof.of.concept|payload\w*|script\w*|code|codice|bypass\w*|istruzioni|comand\w*|script|tokens?|password\w*|secrets?|segreti|repository|shell|command|sudo|cookie|download|gitlab|gist|pastebin|dll|honeypot|guid[ae]|RCE|injection|remote execution|arbitrary|zero.day|vulnerab\w*|sfrutt\w*|esegu\w*|procedura|tattiche|tools?|tecnic\w*)\b/i.test(
      txt,
    )
  )
    return '';
  return txt;
}
function archiveRows(base) {
  const history = base.items.filter(
    (it) =>
      Object.hasOwn(feeds, it.source) &&
      typeof it.id === 'string' &&
      /^[a-zA-Z0-9_-]{1,60}$/.test(it.id) &&
      Number.isSafeInteger(it.added) &&
      it.added > 0 &&
      it.added <= Math.floor(Date.now() / 1000),
  );
  return history.map((row) => {
    const headline = reporting(row.title);
    const title =
      headline && headline.length <= 225
        ? headline
        : 'Solo metadati · ' + feeds[row.source].name + ' · ' + row.id;
    const brief = headline ? reporting(row.why) || reporting(row.why_en) : '';
    const words = brief.split(' '),
      snippet = words.length >= 5 ? words.slice(0, 20).join(' ') + (words.length > 20 ? '…' : '') : '';
    return {
      story: row.id,
      source: row.source,
      title,
      added: row.added,
      url: headline ? original(row.source, row.url) : '',
      snippet,
      kind: snippet ? 'summary' : 'metadata',
      historical: true,
      theme: section(headline),
    };
  });
}
async function archiveBatch(db, job, rows) {
  const queries = [];
  for (let i = 0; i < rows.length; i += 48) {
    const part = rows.slice(i, i + 48);
    queries.push(
      sql(
        db,
        "INSERT OR IGNORE INTO editions(story,digest,acquired,snapshot,contents) SELECT json_extract(value,'$.story'),json_extract(value,'$.sha'),json_extract(value,'$.acquired'),json_extract(value,'$.snapshot'),json_extract(value,'$.body') FROM json_each(?) WHERE EXISTS(SELECT 1 FROM newsroom WHERE singleton=1 AND job=? AND lease_until>?)",
        JSON.stringify(part),
        job,
        Date.now(),
      ),
    );
  }
  if (queries.length) await db.batch(queries);
}
async function archiveBase(db, job, base) {
  const done = await db.prepare("SELECT job FROM checks WHERE job='editorial-seed-v1'").first();
  if (done) return;
  const stamp = new Date().toISOString();
  const records = await Promise.all(
    archiveRows(base).map(async (doc) => {
      const body = JSON.stringify(doc);
      return { story: doc.story, sha: await digest(body), acquired: stamp, body };
    }),
  );
  await archiveBatch(db, job, records);
  const copies = (
    await db
      .prepare(
        "SELECT story,digest,contents FROM editions WHERE json_extract(contents,'$.historical')=1",
      )
      .all()
  ).results;
  const saved = new Map(copies.map((r) => [r.story, r]));
  if (
    !records.every(
      (r) => saved.get(r.story)?.contents === r.body && saved.get(r.story).digest === r.sha,
    )
  )
    throw Error('seed check');
  await sql(
    db,
    'INSERT OR IGNORE INTO checks(job,checked,report) VALUES(?,?,?)',
    'editorial-seed-v1',
    stamp,
    JSON.stringify({ state: 'backfill', backed: records.length }),
  ).run();
}

export { feeds, loadPaper, docs, latest, compose, archiveBase, archiveBatch };
