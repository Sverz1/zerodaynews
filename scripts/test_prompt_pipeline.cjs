const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const root = path.resolve(__dirname, '..');

const skills = JSON.parse(fs.readFileSync(path.join(root, 'scripts/offensive_skills.json'), 'utf8'));
assert.ok(skills.version >= 2);
for (const mode of ['red', 'fix', 'defense', 'identifyBreach', 'recovery', 'purple']) {
  assert.equal(typeof skills.modes[mode], 'string');
  assert.ok(skills.modes[mode].length > 80);
}
assert.match(skills.modes.fix, /WITHOUT executing any exploit|no exploit|senza.*exploit|local CLI/i);
assert.match(skills.modes.red, /stealth|evasive|OPSEC/i);
assert.match(skills.modes.purple, /First|offensive|exploit/i);
for (const key of ['webapp', 'redteam', 'network', 'cloud', 'ai', 'mobile', 'crypto', 'supply', 'identita', 'ot']) {
  assert.ok(skills.verticals[key]?.skills?.length, key);
  assert.ok(skills.verticals[key]?.method?.length > 80, key);
}
assert.ok(skills.core.some(line => /patch diff/i.test(line)));
assert.ok(skills.core.some(line => /raw cve/i.test(line)));

const gen = fs.readFileSync(path.join(root, 'scripts/generate_prompts.mjs'), 'utf8');
assert.match(gen, /vertical-evidence-v3/);
assert.match(gen, /RAW COLLECTED EVIDENCE/);
assert.match(gen, /raw patch diff/i);
assert.match(gen, /adversarially refine/i);
assert.match(gen, /patchDiffs/);
assert.match(gen, /reasoningParam/);
assert.match(gen, /1200-1800 character/);
assert.match(gen, /PROMPT_REFINE_MODES/);
assert.match(gen, /reusedFrom/);
assert.match(gen, /refineApplied/);

const sampleZip = path.join(root, 'archive/pocs/radvansec/CVE-2026-140097.zip');
if (fs.existsSync(sampleZip)) {
  const out = JSON.parse(execFileSync('python3', [path.join(root, 'scripts/extract_poc.py'), sampleZip], { encoding: 'utf8', maxBuffer: 8 * 1024 * 1024 }));
  assert.ok(out.files_total >= 1);
  assert.ok(out.excerpt.length > 100);
  assert.match(out.excerpt, /FILE:/);
}
console.log('Prompt pipeline tests OK');
