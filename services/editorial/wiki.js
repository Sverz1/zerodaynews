import { encode, digest, versionName, plain } from './support.js';
import { feeds } from './edition.js';

const stampValue = (row) =>
  row.snapshot && Number.isFinite(Date.parse(row.snapshot)) ? row.snapshot : null;
function zipText(files) {
  // Small UTF-8 Markdown export, stored uncompressed.
  let parts = [],
    central = [],
    offset = 0;
  const w = (n) => [n & 255, (n >> 8) & 255],
    d = (n) => [...w(n), ...w(n >>> 16)];
  for (const [file, text] of files) {
    const name = encode(file),
      data = encode(text);
    let crc = -1;
    for (const x of data) {
      crc ^= x;
      for (let i = 0; i < 8; i++) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
    }
    const info = [
      ...w(20),
      ...w(2048),
      0,
      0,
      0,
      0,
      33,
      0,
      ...d(~crc),
      ...d(data.length),
      ...d(data.length),
      ...w(name.length),
      0,
      0,
    ];
    const local = Uint8Array.from([80, 75, 3, 4, ...info, ...name]);
    central.push(
      Uint8Array.from([80, 75, 1, 2, ...w(20), ...info, ...Array(10).fill(0), ...d(offset), ...name]),
    );
    parts.push(local, data);
    offset += local.length + data.length;
  }
  const size = central.reduce((n, a) => n + a.length, 0);
  return new Blob([
    ...parts,
    ...central,
    Uint8Array.from([
      80,
      75,
      5,
      6,
      0,
      0,
      0,
      0,
      ...w(files.size),
      ...w(files.size),
      ...d(size),
      ...d(offset),
      0,
      0,
    ]),
  ]);
}
const esc = (s) =>
  String(s ?? '').replace(
    /[<>"'&]/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
const md = (s) => String(s ?? '').replace(/[\\*_[\]()#<>|~!]/g, '\\$&');
function wikiFiles(rows, history) {
  const files = new Map(),
    credits = {},
    topics = {};
  const link = '[Catalogo](../index.md)';
  const names = {
    policy: 'Politiche pubbliche e privacy',
    industry: 'Imprese e lavoro',
    news: 'Cronaca digitale',
  };
  for (const row of rows) {
    const doc = JSON.parse(row.contents),
      source = feeds[doc.source].name,
      id = row.id;
    const topic = doc.theme || 'news',
      file = 'raw/' + versionName(row);
    const meta =
      doc.kind === 'excerpt'
        ? 'Estratto parziale del feed'
        : doc.kind === 'summary'
          ? 'Sintesi editoriale'
          : 'Solo titolo e metadati';
    const item = '- [' + md(doc.title) + '](../' + file + ') · ' + meta + ' · ' + row.acquired;
    (credits[doc.source] ??= []).push(item);
    (topics[topic] ??= []).push(item);
    files.set(
      file,
      [
        '# ' + md(doc.title),
        '',
        meta,
        '',
        md(doc.snippet),
        '',
        '- Fonte · [' + source + '](../wiki/' + doc.source + '.md)',
        '- Tema · [' + names[topic] + '](../wiki/' + topic + '.md)',
        '- Pubblicazione · ' + new Date(doc.added * 1000).toISOString(),
        '- Snapshot · ' + (stampValue(row) || 'Ora di acquisizione non disponibile'),
        '- Archiviazione · ' + row.acquired,
        '- File · ' + versionName(row),
        '- Versione · ' + row.id,
        '- Originale · ' + (doc.url ? '[Articolo](' + doc.url + ')' : 'Collegamento non disponibile'),
        '- Impronta SHA-256 del record · ' + row.digest,
        '',
        link,
        '',
      ].join('\n'),
    );
  }
  const sources = Object.keys(credits).map((k) => '[' + feeds[k].name + '](' + k + '.md)');
  const catalog = [
    '# 0dayNews · Second Brain',
    '',
    'Cronaca editoriale conservata per data, testata e tema. Le versioni precedenti rimangono consultabili.',
    '',
    '[Schema](schema.md) · [Registro](log.md)',
    '',
    '## Temi',
    '',
    ...Object.keys(topics).map(
      (k) => '- [' + names[k] + '](wiki/' + k + '.md) · ' + topics[k].length + ' versioni.',
    ),
    '',
    '## Fonti',
    '',
  ];
  const topicLinks = Object.keys(topics)
    .map((k) => '[' + names[k] + '](' + k + '.md)')
    .join(' · ');
  for (const [k, v] of Object.entries(topics)) {
    files.set(
      'wiki/' + k + '.md',
      ['# ' + names[k], '', link + ' · ' + sources.join(' · '), '', ...v, ''].join('\n'),
    );
  }
  for (const [source, items] of Object.entries(credits)) {
    const name = feeds[source].name;
    catalog.push(
      '- [' + name + '](wiki/' + source + '.md) · ' + items.length + ' versioni editoriali.',
    );
    files.set(
      'wiki/' + source + '.md',
      ['# ' + name, '', link + ' · ' + topicLinks, '', ...items, ''].join('\n'),
    );
  }
  const log = ['# Registro', '', '[Catalogo](index.md)', ''];
  for (const check of history) {
    const r = JSON.parse(check.report);
    log.push(
      '- ' +
        check.checked +
        ' · ' +
        r.state +
        ' · ' +
        (r.available || []).length +
        ' fonti lette' +
        (r.added == null ? '' : ' · ' + r.added + ' nuove notizie'),
    );
    if (r.counts)
      for (const [k, v] of Object.entries(r.counts)) {
        log.push(
          '  - ' +
            feeds[k].name +
            ' · ' +
            (v ? v.read + ' voci lette, ' + v.eligible + ' idonee' : 'lettura non riuscita'),
        );
      }
    for (const row of rows.filter((x) => x.acquired === check.checked).reverse())
      log.push('  - [Versione ' + row.id + '](raw/' + row.id + '-' + row.digest.slice(0, 12) + '.md)');
  }
  files.set('log.md', log.join('\n') + '\n');
  files.set('index.md', catalog.join('\n') + '\n');
  files.set(
    'schema.md',
    [
      '# Schema',
      '',
      '[Catalogo](index.md)',
      '',
      'Ogni pagina raw rappresenta una versione acquisita. La pubblicazione riguarda l’articolo. Snapshot riporta l’ora in cui il server ha acquisito quella versione, se disponibile. Per una sintesi storica la data di importazione resta separata e non sostituisce la data mancante. Le date del file sono UTC. La chiave della notizia si basa sulla fonte e sull’indirizzo originale oppure sul titolo normalizzato. A parità di contenuto non viene creata una nuova versione.',
      'Un estratto deriva dalla descrizione del feed ed è parziale. Una sintesi è un testo redazionale. Il termine originale indica la pagina della testata. Nessun testo integrale viene importato in questa edizione.',
      'Le pagine wiki raggruppano le versioni per fonte e per tema. Il registro segue l’ordine dei controlli. La scomparsa dal feed lascia disponibili le copie precedenti.',
      '',
    ].join('\n'),
  );
  return files;
}
async function wiki(path, u, db) {
  const rows = (await db.prepare('SELECT * FROM editions ORDER BY id DESC').all()).results;
  const history = (await db.prepare('SELECT * FROM checks ORDER BY rowid ASC').all()).results;
  if (path === '/wiki/' || path === '/wiki/index.html') {
    const en = u.searchParams.get('lang') === 'en',
      txt = (it, enText) => (en ? enText : it);
    const chosen = Number(u.searchParams.get('copy'));
    const count = new Set(rows.map((r) => r.story)).size;
    const stamp = (s) => s.slice(0, 19).replace('T', ' ') + ' UTC';
    const snap = (r) =>
      stampValue(r)
        ? '<time datetime="' + esc(r.snapshot) + '">' + stamp(r.snapshot) + '</time>'
        : txt('Ora non disponibile', 'Time unavailable');
    const last = history
      .map((r) => JSON.parse(r.report))
      .filter((r) => r.counts)
      .at(-1);
    const stats = Object.fromEntries(
      Object.keys(feeds).map((k) => [k, { summary: 0, metadata: 0, excerpt: 0 }]),
    );
    const newest = new Set();
    for (const row of rows) {
      if (newest.has(row.story)) continue;
      newest.add(row.story);
      const doc = JSON.parse(row.contents);
      stats[doc.source][doc.kind]++;
    }
    const coverage =
      '<details class="coverage"><summary>' +
      txt('Copertura per fonte', 'Source coverage') +
      '</summary><small>' +
      txt(
        'Ultime versioni · sintesi / estratti / solo metadati',
        'Latest versions · summaries / excerpts / metadata only',
      ) +
      '</small>' +
      Object.entries(stats)
        .map(
          ([k, v]) =>
            '<p><b>' +
            esc(feeds[k].name) +
            '</b> · ' +
            [v.summary, v.excerpt, v.metadata].join(' / ') +
            '<small>' +
            (!feeds[k].url
              ? txt('Solo archivio', 'Archive only')
              : !last
                ? txt('In attesa', 'Pending')
                : last.counts[k]
                  ? last.counts[k].read + txt(' voci lette', ' entries read')
                  : txt('Verifica non riuscita', 'Check failed')) +
            '</small></p>',
        )
        .join('') +
      '</details>';
    const body = rows
      .map((row) => {
        const r = JSON.parse(row.contents);
        const kind =
          r.kind === 'excerpt'
            ? txt('Estratto parziale', 'Partial excerpt')
            : r.kind === 'summary'
              ? txt('Sintesi editoriale', 'Editorial summary')
              : txt('Solo metadati', 'Metadata only');
        const filename = versionName(row);
        return (
          '<details id="n' +
          row.id +
          '" ' +
          (chosen === row.id ? 'open' : '') +
          '><summary><small>' +
          esc(feeds[r.source].name) +
          ' · ' +
          txt('Pubblicazione', 'Published') +
          ' · ' +
          stamp(new Date(r.added * 1000).toISOString()) +
          '</small><b>' +
          esc(r.title) +
          '</b></summary><p>' +
          kind +
          '</p><p>' +
          esc(r.snippet) +
          '</p>' +
          '<small>' +
          txt('Archiviazione', 'Archived') +
          ' · ' +
          stamp(row.acquired) +
          ' · ' +
          txt('Versione', 'Version') +
          ' ' +
          row.id +
          '</small>' +
          '<p>' +
          (r.url
            ? '<a rel="noopener noreferrer" target="_blank" href="' +
              esc(r.url) +
              '">' +
              txt('Originale', 'Original') +
              '</a> · '
            : '') +
          '<a class="download" href="/raw/' +
          filename +
          '" download="' +
          filename +
          '">Download</a></p><small>Snapshot · ' +
          snap(row) +
          '</small></details>'
        );
      })
      .join('');
    return plain(
      '<!doctype html><html lang="' +
        (en ? 'en' : 'it') +
        '"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>0dayNews · Second Brain</title><style>:root{color-scheme:light dark;--meta:GrayText;--line:GrayText;--low:LinkText;--ink:CanvasText;--bg:Canvas;--medium:LinkText;font:16px/1.5 system-ui}*{box-sizing:border-box}body{display:block;overflow:auto}body main{display:block;max-width:730px;padding:35px 20px;margin:auto;width:100%;height:auto;overflow:visible} h1{margin:28px 0 8px} main p,main summary{margin:10px 0;line-height:1.55}small{color:var(--meta);display:block}details{border-top:1px solid var(--line);padding:11px 0}summary{cursor:pointer;display:block}summary b{font-weight:550;font-size:1.06rem}main a{color:var(--low);display:inline-block;padding-block:10px}main input{padding:10px 14px;border:1px solid var(--line);border-radius:8px;width:100%;margin:12px 0 20px;background:var(--bg);color:var(--ink)}details[open] summary b{color:var(--medium)}.download{padding:10px 14px;border:1px solid var(--low);border-radius:8px}</style><main><h1>Second Brain</h1><p>' +
        count +
        txt(' notizie · ', ' stories · ') +
        rows.length +
        txt(' versioni', ' versions') +
        '</p><small>' +
        txt(
          '18 testate in archivio · 16 feed diretti. Sintesi, brevi estratti o solo metadati. Nessun testo integrale.',
          '18 publications in the archive · 16 direct feeds. Summaries, partial excerpts or metadata only. No full articles.',
        ) +
        '</small>' +
        coverage +
        '<a href="/wiki/news.zip" download>' +
        txt('Scarica in Markdown', 'Download Markdown') +
        ' (ZIP)</a> · <a href="/log.md">' +
        txt('Registro', 'Check history') +
        '</a><input type="search" aria-label="' +
        txt('Cerca copie', 'Search copies') +
        '" placeholder="' +
        txt('Cerca per titolo, data o fonte', 'Search by title, date or source') +
        '">' +
        (body ||
          '<p>' +
            txt(
              'Nessuna copia salvata. Avvia un controllo dal lettore.',
              'No saved copies yet. Run a check from the reader.',
            ) +
            '</p>') +
        '<script>try{document.documentElement.dataset.theme=localStorage.getItem("astra.defensive-preview.tema")==="chiaro"?"light":"dark"}catch{}const fmt=new Intl.DateTimeFormat(document.documentElement.lang,{year:"numeric",month:"short",day:"numeric",hour:"2-digit",minute:"2-digit",second:"2-digit",timeZoneName:"short"});document.querySelectorAll("time").forEach(t=>{t.textContent=fmt.format(new Date(t.dateTime));t.title=t.dateTime});document.querySelector("input").oninput=e=>document.querySelectorAll("details[id]").forEach(d=>d.hidden=!d.textContent.toLowerCase().includes(e.target.value.toLowerCase().trim()))</script></main></html>',
      'text/html; charset=utf-8',
    );
  }
  await Promise.all(
    rows.map(async (row) => {
      if ((await digest(row.contents)) !== row.digest) throw Error('integrity');
    }),
  );
  const files = wikiFiles(rows, history);
  if (path === '/wiki/news.zip')
    return plain(zipText(files), 'application/zip', {
      'Content-Disposition': 'attachment; filename="0dayNews-Second-Brain.zip"',
    });
  const name = path.slice(1);
  if (files.has(name))
    return name.startsWith('raw/')
      ? plain(files.get(name), 'text/markdown; charset=utf-8', {
          'Content-Disposition': 'attachment; filename="' + name.slice(4) + '"',
        })
      : plain(files.get(name), 'text/plain; charset=utf-8');
  return new Response(null, { status: 404 });
}

export { wiki };
