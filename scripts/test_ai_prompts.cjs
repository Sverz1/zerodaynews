const assert = require('node:assert/strict');
const ai = require('../js/ai.js');

const item = {
  id: 'demo',
  title: 'Demo critical flaw',
  url: 'https://example.org/news',
  cve: ['CVE-2026-12345'],
  vendor: { name: 'Acme' },
  fixes: [
    { kind: 'patch', label: 'Patch', url: 'https://example.org/patch' },
    { kind: 'advisory', label: 'Advisory', url: 'https://example.org/advisory' }
  ],
  pocs: [
    { url: 'https://github.com/acme/poc-one', repo: 'acme/poc-one', stars: 12, cve: 'CVE-2026-12345' },
    { url: 'https://github.com/acme/poc-two', repo: 'acme/poc-two', stars: 1, cve: 'CVE-2026-12345' }
  ]
};
const data = {
  cves: {
    'CVE-2026-12345': {
      product: 'DemoServer', severity: 'critical', score: 9.8,
      url: 'https://nvd.nist.gov/vuln/detail/CVE-2026-12345'
    }
  }
};

for (const kind of ['fix', 'defense', 'red', 'purple']) {
  const messages = ai.buildMessages({ kind, lang: 'it', item, code: 'CVE-2026-12345', data });
  assert.equal(messages.length, 2);
  assert.equal(messages[0].role, 'system');
  const text = messages[1].content;
  assert(text.includes('CVE-2026-12345'));
  assert(text.includes('DemoServer'));
  assert(text.includes('https://github.com/acme/poc-one'));
  assert(text.includes('https://github.com/acme/poc-two'));
  assert(text.includes('https://example.org/patch'));
  assert(text.includes('https://nvd.nist.gov/vuln/detail/CVE-2026-12345'));
  assert(!text.includes('github.com/evil'));
  if (kind === 'red') assert(text.includes('RED TEAM') && /attivo|ACTIVE/.test(text));
  if (kind === 'fix') assert(text.includes('FIX') && /senza eseguire exploit|without executing any exploit|CLI|log/i.test(text));
  if (kind === 'purple') assert(text.includes('PURPLE TEAM') && /scudo e spada|sword and shield/i.test(text));
  if (kind === 'defense') assert(text.includes('DEFENSE') && /senza sfruttare|without exploiting/i.test(text));
}

const en = ai.buildMessages({ kind: 'purple', lang: 'en', item, code: 'CVE-2026-12345', data });
assert(en[1].content.includes('OUTPUT LANGUAGE: English'));
assert(en[1].content.includes('sword and shield'));
assert.equal(ai.cleanOutput('```text\nhello\n```'), 'hello');
assert.equal(ai.cleanOutput('a \u2014 b \u2013 c'), 'a - b - c');

// A news item without CVE still supports PoC-driven prompts and never invents a CVE.
const noCve = ai.buildMessages({ kind: 'red', lang: 'it', item: { id: 'x', title: 'Demo', pocs: [{ url: 'https://github.com/acme/poc-one', repo: 'acme/poc-one', stars: 1 }] }, data });
assert(noCve[1].content.includes('https://github.com/acme/poc-one'));
assert(!noCve[1].content.includes('CVE-2026-12345'));
console.log('AI prompt tests OK');
