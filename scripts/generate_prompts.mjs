#!/usr/bin/env node
// Generate cached OpenRouter operational prompts for every vulnerability item.
// Runs in GitHub Actions with OPENROUTER_API_KEY from repository secrets.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
global.window = {};
require(path.join(ROOT, 'data.js'));
require(path.join(ROOT, 'js/ai.js'));
const DATA = global.window.OBS_DATA;
const AI = global.window.ZeroPromptAI || require(path.join(ROOT, 'js/ai.js'));
const OUT_DIR = path.join(ROOT, 'prompts');
const INDEX_FILE = path.join(OUT_DIR, 'index.js');

const API_KEY = process.env.OPENROUTER_API_KEY || process.env.OPENROUTERAPI || '';
const MODEL = process.env.OPENROUTER_MODEL || 'deepseek/deepseek-v4.1-flash-1214';
const CONCURRENCY = Math.max(1, Math.min(32, Number(process.env.PROMPT_CONCURRENCY) || 12));
const LIMIT = Math.max(0, Number(process.env.PROMPT_LIMIT) || 0);
const LANGS = (process.env.PROMPT_LANGS || 'it,en').split(',').map(x => x.trim()).filter(x => x === 'it' || x === 'en');
const MODES = (process.env.PROMPT_MODES || 'fix,defense,red,purple').split(',').map(x => x.trim()).filter(x => AI.MODES.includes(x));
const API = 'https://openrouter.ai/api/v1/chat/completions';

function readItemCache(id) {
  try {
    const raw = fs.readFileSync(path.join(OUT_DIR, id + '.json'), 'utf8');
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch { return {}; }
}
function cleanOutput(raw) {
  let text = typeof raw === 'string' ? raw.trim() : '';
  text = text.replace(/^```(?:[a-zA-Z0-9_-]+)?\s*\n?/, '').replace(/\n?```\s*$/, '').trim();
  return text.replace(/[\u2013\u2014]/g, '-');
}
async function requestPrompt(mode, lang, item, code) {
  const messages = AI.buildMessages({ kind: mode, lang, item, code: code || '', data: DATA });
  const body = JSON.stringify({
    model: MODEL,
    messages,
    temperature: 0.1,
    max_tokens: 2600,
    reasoning: { effort: 'low' }
  });
  let lastError = '';
  for (let attempt = 1; attempt <= 4; attempt++) {
    try {
      const res = await fetch(API, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + API_KEY,
          'HTTP-Referer': 'https://sverz1.github.io/zerodaynews/',
          'X-Title': '0dayNews prompt cache'
        },
        body,
        signal: AbortSignal.timeout(Number(process.env.PROMPT_TIMEOUT_MS) || 60000)
      });
      if (res.status === 429 || res.status >= 500) {
        lastError = 'HTTP ' + res.status;
        await new Promise(r => setTimeout(r, 1500 * attempt * attempt));
        continue;
      }
      const payload = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(payload?.error?.message || ('HTTP ' + res.status));
      const raw = payload?.choices?.[0]?.message?.content || '';
      const prompt = cleanOutput(raw);
      if (!prompt) throw new Error('empty response');
      return { prompt, model: payload.model || MODEL, generatedAt: new Date().toISOString() };
    } catch (error) {
      lastError = String(error?.message || error).slice(0, 300);
      if (attempt < 4) await new Promise(r => setTimeout(r, 1200 * attempt * attempt));
    }
  }
  throw new Error(lastError || 'OpenRouter request failed');
}

function codesFor(item) {
  return [...new Set((item.cve || [])
    .filter(code => typeof code === 'string' && /^CVE-\d{4}-\d{4,}$/i.test(code.trim()))
    .map(code => code.trim().toUpperCase()))];
}
function modesFor(item, codes) {
  const show = !!(codes.length || item.poc?.available);
  return MODES.filter(mode => mode === 'fix' ? codes.length > 0 : show);
}

async function main() {
  if (!API_KEY) throw new Error('OPENROUTER_API_KEY is required (repository secret OPENROUTERAPI)');
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const modeOrder = ['red', 'purple', 'fix', 'defense', 'identifyBreach', 'recovery'];
  const langOrder = ['en', 'it'];
  const items = (DATA.items || []).filter(it => (it.cve?.length || it.poc?.available))
    .slice().sort((a, b) => (b.added || 0) - (a.added || 0));
  const priority = (process.env.PROMPT_PRIORITY_IDS || '').split(',').map(x => x.trim()).filter(Boolean);
  const priorityRank = id => priority.includes(id) ? priority.indexOf(id) : 10000;
  items.sort((a, b) => priorityRank(a.id) - priorityRank(b.id) || (b.added || 0) - (a.added || 0));
  const tasks = [];
  for (const item of items) {
    const codes = codesFor(item);
    const codeList = codes.length ? codes : [''];
    const modes = modesFor(item, codes).sort((a, b) => modeOrder.indexOf(a) - modeOrder.indexOf(b));
    for (const mode of modes) {
      for (const lang of LANGS.slice().sort((a, b) => langOrder.indexOf(a) - langOrder.indexOf(b))) {
        for (const code of codeList) tasks.push({ item, mode, code, lang });
      }
    }
  }
  const limited = LIMIT > 0 ? tasks.slice(0, LIMIT) : tasks;
  const caches = new Map();
  const writtenIds = new Set(fs.readdirSync(OUT_DIR).filter(name => /^[a-f0-9]{8}\.json$/.test(name)).map(name => name.replace(/\.json$/, '')));
  const writeIndex = () => {
    const ids = {};
    for (const id of [...writtenIds].sort()) ids[id] = 1;
    fs.writeFileSync(INDEX_FILE, 'window.OBS_PROMPT_ITEMS = ' + JSON.stringify(ids) + ';\n');
  };
  const loadCache = item => {
    if (!caches.has(item.id)) caches.set(item.id, readItemCache(item.id));
    return caches.get(item.id);
  };
  const persist = id => {
    const file = path.join(OUT_DIR, id + '.json');
    fs.writeFileSync(file, JSON.stringify(caches.get(id)) + '\n');
    if (!writtenIds.has(id)) { writtenIds.add(id); writeIndex(); }
  };
  let done = 0, generated = 0, failed = 0;
  let cursor = 0;
  async function worker() {
    while (true) {
      const idx = cursor++;
      if (idx >= limited.length) return;
      const task = limited[idx];
      const cache = loadCache(task.item);
      const key = `${task.code || '-'}:${task.lang}:${task.mode}`;
      if (cache[key]?.prompt) { done++; continue; }
      try {
        const entry = await requestPrompt(task.mode, task.lang, task.item, task.code);
        cache[key] = entry;
        persist(task.item.id);
        generated++;
      } catch (error) {
        failed++;
        console.error(`FAIL ${task.item.id} ${key}: ${String(error?.message || error).slice(0, 160)}`);
        if (failed >= 40 && generated === 0) throw new Error('OpenRouter requests are all failing; stopping');
      }
      done++;
      if (done % 25 === 0 || done === limited.length) console.log(`Progress ${done}/${limited.length} generated=${generated} failed=${failed}`);
    }
  }
  await Promise.all(Array.from({ length: Math.min(CONCURRENCY, limited.length || 1) }, worker));
  writeIndex();
  console.log(`Done: ${generated} generated, ${failed} failed, ${writtenIds.size} cached items`);
}
main().catch(error => { console.error(error?.message || error); process.exit(1); });
