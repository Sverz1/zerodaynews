#!/usr/bin/env node
// Generate vertical, evidence-grounded OpenRouter prompts for every promptable item.
// Pipeline: raw CVE + raw archived PoC -> offensive dossier -> draft prompts -> adversarial refinement.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const require = createRequire(import.meta.url);
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
global.window = {};
require(path.join(ROOT, 'data.js'));
const DATA = global.window.OBS_DATA;
const AI = global.window.ZeroPromptAI || require(path.join(ROOT, 'js/ai.js'));
const SKILLS = JSON.parse(fs.readFileSync(path.join(ROOT, 'scripts/offensive_skills.json'), 'utf8'));
const OUT_DIR = path.join(ROOT, 'prompts');
const ANALYSIS_DIR = path.join(OUT_DIR, 'analysis');
const INDEX_FILE = path.join(OUT_DIR, 'index.js');
const USAGE_FILE = path.join(OUT_DIR, 'usage.json');
const DAILY_BUDGET_USD = Math.max(0, Number(process.env.PROMPT_DAILY_BUDGET_USD ?? 1.00));
const MONTHLY_BUDGET_USD = Math.max(0, Number(process.env.PROMPT_MONTHLY_BUDGET_USD ?? 4.00));
const CALL_RESERVE_USD = Math.max(0, Number(process.env.PROMPT_CALL_RESERVE_USD ?? 0.005));
const DRY_RUN = process.env.PROMPT_DRY_RUN === '1';
const EVIDENCE_CACHE = process.env.PROMPT_EVIDENCE_CACHE || path.join(ROOT, '.cache', 'evidence');
const PYTHON = process.env.PYTHON_BIN || 'python3';

const API_KEY = process.env.OPENROUTER_API_KEY || process.env.OPENROUTERAPI || '';
const MODEL = process.env.OPENROUTER_MODEL || 'deepseek/deepseek-v4.1-flash-1214';
const ANALYSIS_MODEL = process.env.OPENROUTER_ANALYSIS_MODEL || MODEL;
const REFINE_MODEL = process.env.OPENROUTER_REFINE_MODEL || MODEL;
const CONCURRENCY = Math.max(1, Math.min(64, Number(process.env.PROMPT_CONCURRENCY) || 8));
const LIMIT = Math.max(0, Number(process.env.PROMPT_LIMIT) || 0);
const LANGS = (process.env.PROMPT_LANGS || 'it,en').split(',').map(x => x.trim()).filter(x => x === 'it' || x === 'en');
const MODES = (process.env.PROMPT_MODES || 'fix,defense,red,purple').split(',').map(x => x.trim()).filter(x => AI.MODES.includes(x));
const REFINE_MODES = new Set((process.env.PROMPT_REFINE_MODES ?? 'red,purple').split(',').map(x => x.trim()).filter(x => MODES.includes(x)));
const PROMPT_STYLE_VERSION = 'concise-v1';
const BATCH_SIZE = Math.max(1, Math.min(6, Number(process.env.PROMPT_BATCH_SIZE) || 6));
const FORCE = process.env.PROMPT_FORCE === '1';
const POC_LIMIT = Math.max(1, Math.min(8, Number(process.env.PROMPT_POC_LIMIT) || 5));
const PIPELINE_VERSION = 'vertical-evidence-v3';
const ANALYSIS_VERSION = 2;
const API = 'https://openrouter.ai/api/v1/chat/completions';
const MAX_CVE_CHARS = 14000;
const MAX_PROMPT_POC_CHARS = 9000;
const MAX_URL_SOURCE_CHARS = 8000;
const MAX_PATCH_DIFF_CHARS = 22000;

const sleep = ms => new Promise(r => setTimeout(r, ms));
const sha256 = value => crypto.createHash('sha256').update(value).digest('hex');
const clip = (text, n) => {
  const s = String(text ?? '');
  return s.length <= n ? s : s.slice(0, n).trimEnd() + '\n...[truncated]';
};

function cleanOutput(raw) {
  let text = typeof raw === 'string' ? raw.trim() : '';
  text = text.replace(/^```(?:[a-zA-Z0-9_-]+)?\s*\n?/, '').replace(/\n?```\s*$/, '').trim();
  return text.replace(/[\u2013\u2014]/g, '-');
}
function parseJsonObject(raw) {
  let text = cleanOutput(raw);
  const start = text.indexOf('{');
  const end = text.lastIndexOf('}');
  if (start < 0 || end <= start) throw new Error('response is not a JSON object');
  text = text.slice(start, end + 1);
  const obj = JSON.parse(text);
  if (!obj || typeof obj !== 'object' || Array.isArray(obj)) throw new Error('JSON root is not an object');
  return obj;
}

function reasoningParam(value) {
  if (!value || value === 'off' || value === 'none' || value === false) return { enabled: false };
  return { effort: value };
}

async function chat({ model, messages, maxTokens = 6000, temperature = 0.15, timeoutMs = 120000, reasoning = process.env.PROMPT_REASONING || 'off' }) {
  if (!API_KEY) throw new Error('OPENROUTER_API_KEY is required (repository secret OPENROUTERAPI)');
  const body = JSON.stringify({
    model,
    messages,
    temperature,
    max_tokens: maxTokens,
    reasoning: reasoningParam(reasoning)
  });
  let lastError = '';
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const res = await fetch(API, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': 'Bearer ' + API_KEY,
          'HTTP-Referer': 'https://sverz1.github.io/zerodaynews/',
          'X-Title': '0DayNews vertical prompt cache'
        },
        body,
        signal: AbortSignal.timeout(timeoutMs)
      });
      if (res.status === 429 || res.status >= 500) {
        lastError = 'HTTP ' + res.status;
        const retry = Number(res.headers.get('retry-after')) || 0;
        await sleep(retry ? Math.min(15000, retry * 1000) : 1500 * attempt * attempt);
        continue;
      }
      const payload = await res.json().catch(() => ({}));
      if (!res.ok) {
        const msg = payload?.error?.message || ('HTTP ' + res.status);
        if ([400, 401, 402, 403].includes(res.status)) {
          const fatal = new Error(msg);
          fatal.fatal = true;
          throw fatal;
        }
        lastError = msg;
        if (attempt < 3) await sleep(1200 * attempt * attempt);
        continue;
      }
      const content = payload?.choices?.[0]?.message?.content || '';
      if (!content.trim()) throw new Error('empty response');
      if (process.env.PROMPT_DEBUG === '1') console.error(`CHAT ${model} finish=${payload?.choices?.[0]?.finish_reason} usage=${JSON.stringify(payload.usage)}`);
      return { content, model: payload.model || model, usage: payload.usage || null, finishReason: payload?.choices?.[0]?.finish_reason || '' };
    } catch (error) {
      if (error?.fatal) throw error;
      lastError = String(error?.message || error).slice(0, 300);
      if (attempt < 3) await sleep(1200 * attempt * attempt);
    }
  }
  throw new Error(lastError || 'OpenRouter request failed');
}

async function callJson({ model, messages, maxTokens, temperature, label, retryTruncated = false, reasoning = process.env.PROMPT_REASONING || 'off' }) {
  if (!canSpend()) throw new Error('PROMPT_BUDGET_EXCEEDED');
  let last = '';
  let budget = maxTokens;
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      if (!canSpend()) throw new Error('PROMPT_BUDGET_EXCEEDED');
      reservedUsd += CALL_RESERVE_USD;
      let res;
      try {
        res = await chat({ model, messages, maxTokens: budget, temperature, reasoning });
      } finally {
        reservedUsd = Math.max(0, reservedUsd - CALL_RESERVE_USD);
      }
      recordSpend(res.usage, label);
      if (res.finishReason === 'length') {
        if (retryTruncated && budget < 16000) {
          budget = Math.min(16000, budget + 3500);
          last = 'truncated JSON, increasing token budget';
          continue;
        }
        throw new Error('JSON response truncated');
      }
      const obj = parseJsonObject(res.content);
      return { obj, model: res.model, usage: res.usage };
    } catch (error) {
      last = String(error?.message || error).slice(0, 240);
      if (error?.fatal || /PROMPT_BUDGET_EXCEEDED/.test(last)) throw error;
      if (/truncated/i.test(last)) throw new Error(`${label || 'JSON generation'} failed: ${last}`);
      if (attempt < 3) await sleep(800 * attempt);
    }
  }
  throw new Error(`${label || 'JSON generation'} failed: ${last}`);
}

function readJson(file) {
  try { return JSON.parse(fs.readFileSync(file, 'utf8')); } catch { return null; }
}
function ensureDir(dir) { fs.mkdirSync(dir, { recursive: true }); }
function writeFileAtomic(file, content) {
  ensureDir(path.dirname(file));
  const tmp = file + '.' + process.pid + '.tmp';
  fs.writeFileSync(tmp, content);
  fs.renameSync(tmp, file);
}

function loadPromptUsage() {
  const today = new Date().toISOString().slice(0, 10);
  const month = today.slice(0, 7);
  let data = readJson(USAGE_FILE) || {};
  if (data.day !== today) { data.day = today; data.day_usd = 0; }
  if (data.month !== month) { data.month = month; data.month_usd = 0; }
  data.day_usd = Number(data.day_usd) || 0;
  data.month_usd = Number(data.month_usd) || 0;
  return data;
}
let promptUsage = loadPromptUsage();
let reservedUsd = 0;
function daysLeftInMonth() {
  const now = new Date();
  const last = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth() + 1, 0)).getUTCDate();
  return Math.max(1, last - now.getUTCDate() + 1);
}
function availableToday() {
  const dayLeft = DAILY_BUDGET_USD - promptUsage.day_usd;
  const monthLeft = MONTHLY_BUDGET_USD - promptUsage.month_usd;
  return Math.max(0, Math.min(dayLeft, monthLeft / daysLeftInMonth()));
}
function canSpend() {
  if (DAILY_BUDGET_USD <= 0 || MONTHLY_BUDGET_USD <= 0) return false;
  return availableToday() - reservedUsd > Math.max(0.0001, CALL_RESERVE_USD);
}
function recordSpend(usage, label = '') {
  const cost = Math.max(0, Number(usage?.cost) || 0);
  const promptTokens = Math.max(0, Number(usage?.prompt_tokens) || 0);
  const completionTokens = Math.max(0, Number(usage?.completion_tokens) || 0);
  const reasoningTokens = Math.max(0, Number(usage?.completion_tokens_details?.reasoning_tokens) || 0);
  const cachedTokens = Math.max(0, Number(usage?.prompt_tokens_details?.cached_tokens) || 0);
  if (!cost && !promptTokens && !completionTokens) return;
  promptUsage.day_usd = Number((promptUsage.day_usd + cost).toFixed(6));
  promptUsage.month_usd = Number((promptUsage.month_usd + cost).toFixed(6));
  promptUsage.prompt_tokens = (Number(promptUsage.prompt_tokens) || 0) + promptTokens;
  promptUsage.completion_tokens = (Number(promptUsage.completion_tokens) || 0) + completionTokens;
  promptUsage.reasoning_tokens = (Number(promptUsage.reasoning_tokens) || 0) + reasoningTokens;
  promptUsage.cached_tokens = (Number(promptUsage.cached_tokens) || 0) + cachedTokens;
  promptUsage.calls = (Number(promptUsage.calls) || 0) + 1;
  promptUsage.last_run = new Date().toISOString();
  promptUsage.last_label = label.slice(0, 120);
  writeFileAtomic(USAGE_FILE, JSON.stringify(promptUsage, null, 2) + '\n');
}

// --- Raw evidence collection -------------------------------------------------

async function fetchCveRecord(code) {
  const cacheDir = path.join(EVIDENCE_CACHE, 'cve');
  ensureDir(cacheDir);
  const cacheFile = path.join(cacheDir, code + '.json');
  const cached = readJson(cacheFile);
  if (cached && cached.raw) return cached;
  const candidates = [
    { url: `https://cveawg.mitre.org/api/cve/${encodeURIComponent(code)}`, source: 'cve-services' },
    { url: `https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=${encodeURIComponent(code)}`, source: 'nvd' }
  ];
  for (const item of candidates) {
    try {
      const res = await fetch(item.url, {
        headers: { 'User-Agent': '0DayNews prompt pipeline', 'Accept': 'application/json' },
        signal: AbortSignal.timeout(30000)
      });
      if (!res.ok) continue;
      const raw = await res.json();
      const wrapper = { code, source: item.source, url: item.url, fetchedAt: new Date().toISOString(), raw };
      fs.writeFileSync(cacheFile, JSON.stringify(wrapper));
      return wrapper;
    } catch { /* try next source */ }
  }
  return { code, source: 'metadata-only', url: `https://nvd.nist.gov/vuln/detail/${code}`, error: 'raw CVE lookup failed', raw: null };
}

function runExtract(pathname) {
  try {
    const out = execFileSync(PYTHON, [path.join(ROOT, 'scripts/extract_poc.py'), pathname], {
      encoding: 'utf8', maxBuffer: 8 * 1024 * 1024, timeout: 30000
    });
    return JSON.parse(out);
  } catch (error) {
    return { path: pathname, error: String(error?.message || error).slice(0, 200), excerpt: '', files: [] };
  }
}

async function pocEvidence(poc, selectedCode) {
  const repo = String(poc.repo || poc.name || poc.url || '').replace(/^https?:\/\/github\.com\//, '').replace(/\/$/, '');
  const out = {
    repo,
    url: poc.url || poc.remote_url || (repo ? 'https://github.com/' + repo : ''),
    cve: poc.cve || '',
    stars: Number.isFinite(Number(poc.stars)) ? Number(poc.stars) : null,
    local: poc.local || '',
    captured_at: poc.captured_at || '',
    remote_alive: poc.remote_alive !== false,
    kind: 'none',
    files_total: 0,
    files: [],
    excerpt: '',
    truncated: false
  };
  if (poc.local) {
    const localPath = path.resolve(ROOT, poc.local);
    if (localPath.startsWith(ROOT + path.sep) && fs.existsSync(localPath)) {
      const stat = fs.statSync(localPath);
      const cacheDir = path.join(EVIDENCE_CACHE, 'poc');
      ensureDir(cacheDir);
      const cacheKey = sha256(localPath + ':' + stat.size + ':' + stat.mtimeMs).slice(0, 24);
      const cacheFile = path.join(cacheDir, cacheKey + '.json');
      let extracted = readJson(cacheFile);
      if (!extracted) {
        extracted = runExtract(localPath);
        fs.writeFileSync(cacheFile, JSON.stringify(extracted));
      }
      out.kind = extracted.kind || 'local';
      out.files_total = extracted.files_total || 0;
      out.files = extracted.files || [];
      out.excerpt = extracted.excerpt || '';
      out.truncated = !!extracted.truncated;
      if (extracted.error) out.error = extracted.error;
    }
  }
  if (!out.excerpt && /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repo)) {
    // Fallback for a fresh item whose archive copy is not ready yet.
    const cacheDir = path.join(EVIDENCE_CACHE, 'raw-readme');
    ensureDir(cacheDir);
    const cacheFile = path.join(cacheDir, repo.replace('/', '__') + '.json');
    let remote = readJson(cacheFile);
    if (!remote) {
      for (const name of ['README.md', 'readme.md']) {
        try {
          const res = await fetch(`https://raw.githubusercontent.com/${repo}/HEAD/${name}`, {
            headers: { 'User-Agent': '0DayNews prompt pipeline' }, signal: AbortSignal.timeout(20000)
          });
          if (!res.ok) continue;
          const text = await res.text();
          remote = { kind: 'remote-readme', excerpt: clip(text, 8000), files: [name], files_total: 1 };
          fs.writeFileSync(cacheFile, JSON.stringify(remote));
          break;
        } catch { /* ignore */ }
      }
    }
    if (remote) {
      out.kind = remote.kind || 'remote-readme';
      out.files = remote.files || ['README.md'];
      out.files_total = remote.files_total || 1;
      out.excerpt = remote.excerpt || '';
    }
  }
  return out;
}

const PALETTE = {
  html: html => html
    .replace(/<script\b[^>]*>[\s\S]*?<\/script>/gi, ' ')
    .replace(/<style\b[^>]*>[\s\S]*?<\/style>/gi, ' ')
    .replace(/<noscript\b[^>]*>[\s\S]*?<\/noscript>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'")
    .replace(/\s+/g, ' ').trim()
};

function urlCacheFile(url) {
  const dir = path.join(EVIDENCE_CACHE, 'url');
  ensureDir(dir);
  return path.join(dir, sha256(url).slice(0, 32) + '.json');
}

async function fetchUrlSource(url, { limit = MAX_URL_SOURCE_CHARS, kind = 'reference', label = '', tags = [] } = {}) {
  const clean = String(url || '').trim();
  if (!/^https?:\/\//i.test(clean)) return null;
  const cacheFile = urlCacheFile(clean);
  let cached = readJson(cacheFile);
  if (!cached) {
    const entry = { url: clean, kind, label, tags, fetchedAt: new Date().toISOString(), status: 0, contentType: '', text: '', truncated: false, error: '' };
    try {
      const res = await fetch(clean, {
        headers: { 'User-Agent': 'Mozilla/5.0 (compatible; 0DayNews-research/1.0)', 'Accept': 'text/html,application/xhtml+xml,text/plain,application/json,text/x-diff,*/*' },
        redirect: 'follow', signal: AbortSignal.timeout(Number(process.env.SOURCE_TIMEOUT_MS) || 15000)
      });
      entry.status = res.status;
      entry.contentType = res.headers.get('content-type') || '';
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const raw = await res.text();
      const isDiff = /\.(patch|diff)(\?|$)/i.test(clean) || /^@@|diff --git|^--- /m.test(raw.slice(0, 4000));
      entry.isDiff = isDiff;
      entry.text = clip(isDiff ? raw : PALETTE.html(raw), limit);
      entry.truncated = raw.length > entry.text.length + 100;
    } catch (error) {
      entry.error = String(error?.message || error).slice(0, 220);
    }
    cached = entry;
    fs.writeFileSync(cacheFile, JSON.stringify(cached));
  }
  return { ...cached, kind: cached.kind || kind, label: cached.label || label, tags: cached.tags || tags };
}

function diffCandidatesFor(url) {
  const clean = String(url || '').trim();
  const out = [];
  let m;
  if ((m = clean.match(/^https:\/\/github\.com\/([^/]+)\/([^/]+)\/commit\/([0-9a-f]{7,40})(?:[/?#].*)?$/i))) {
    out.push(`https://github.com/${m[1]}/${m[2]}/commit/${m[3]}.diff`);
    out.push(`https://github.com/${m[1]}/${m[2]}/commit/${m[3]}.patch`);
  } else if ((m = clean.match(/^https:\/\/github\.com\/([^/]+)\/([^/]+)\/pull\/(\d+)(?:[/?#].*)?$/i))) {
    out.push(`https://github.com/${m[1]}/${m[2]}/pull/${m[3]}.diff`);
  } else if ((m = clean.match(/^https:\/\/gitlab\.com\/(.+?)\/-\/commit\/([0-9a-f]{7,40})(?:[/?#].*)?$/i))) {
    out.push(`https://gitlab.com/${m[1]}/-/commit/${m[2]}.diff`);
  } else if ((m = clean.match(/^(https:\/\/git\.kernel\.org\/.+?)\/commit\/\?id=([0-9a-f]+)(.*)$/i))) {
    out.push(`${m[1]}/patch/?id=${m[2]}${m[3] || ''}`);
  } else if (/\.(patch|diff)(\?|$)/i.test(clean)) {
    out.push(clean);
  }
  return [...new Set(out)];
}

function cveReferenceList(raw) {
  const out = [];
  const cna = raw?.containers?.cna;
  for (const ref of cna?.references || []) if (ref?.url) out.push(ref);
  for (const adp of raw?.containers?.adp || []) for (const ref of adp?.references || []) if (ref?.url) out.push(ref);
  const nvd = raw?.vulnerabilities?.[0]?.cve?.references;
  if (Array.isArray(nvd)) for (const ref of nvd) if (ref?.url) out.push({ url: ref.url, tags: ref.tags || [] });
  return out;
}

function patchLike(url, tags = [], label = '') {
  return /\.(patch|diff)(\?|$)/i.test(url) ||
    /github\.com\/[^/]+\/[^/]+\/(commit|pull)\//i.test(url) ||
    /gitlab\.com\/.+\/-\/commit\//i.test(url) ||
    /git\.kernel\.org\/.+\/commit\//i.test(url) ||
    tags.some(t => /patch|hotfix|commit|diff|fix/i.test(t)) ||
    /patch|hotfix|diff|commit|fix/i.test(label || '');
}

async function collectExternalSources(item, cves, cveRefsByCode) {
  const candidates = [];
  const seen = new Set();
  const add = (url, meta) => {
    if (!url || !/^https?:\/\//i.test(url) || seen.has(url)) return;
    // NVD/CVE cards are already represented by the raw CVE record.
    if (/nvd\.nist\.gov\/vuln\/detail\//i.test(url) || /cveawg\.mitre\.org\/api\/cve\//i.test(url)) return;
    seen.add(url);
    candidates.push({ url, ...meta });
  };
  for (const fix of item.fixes || []) add(fix.url, { kind: 'fix', label: fix.label || '', cve: fix.cve || '', product: fix.product || '', tags: [fix.kind || 'fix'], priority: 2 });
  for (const ref of item.refs || []) add(ref.url, { kind: 'reference', label: ref.label || '', tags: [], priority: 4 });
  for (const [code, refs] of Object.entries(cveRefsByCode)) {
    for (const ref of refs) {
      const tags = Array.isArray(ref.tags) ? ref.tags : [];
      const isPatch = patchLike(ref.url, tags, ref.name || '');
      add(ref.url, { kind: isPatch ? 'patch-reference' : 'cve-reference', label: ref.name || '', cve: code, tags, priority: isPatch ? 1 : 3 });
    }
  }
  const ordered = candidates.sort((a, b) => (a.priority || 9) - (b.priority || 9)).slice(0, 7);
  const results = await Promise.all(ordered.map(async meta => {
    const out = { source: null, diff: null };
    if (patchLike(meta.url, meta.tags, meta.label) || meta.kind === 'patch' || meta.kind === 'patch-reference') {
      for (const diffUrl of diffCandidatesFor(meta.url).slice(0, 2)) {
        const diff = await fetchUrlSource(diffUrl, { limit: MAX_PATCH_DIFF_CHARS, kind: 'patch-diff', label: meta.label, tags: meta.tags });
        if (diff && diff.text && !diff.error && /(?:^diff --git|^--- |^\+\+\+ |@@ )/m.test(diff.text)) {
          out.diff = {
            sourceUrl: meta.url, url: diff.url, label: meta.label || '', cve: meta.cve || '',
            text: diff.text, truncated: !!diff.truncated, fetchedAt: diff.fetchedAt
          };
          break;
        }
      }
    }
    const source = await fetchUrlSource(meta.url, { limit: meta.kind === 'fix' ? 9000 : MAX_URL_SOURCE_CHARS, kind: meta.kind, label: meta.label, tags: meta.tags });
    if (source && (source.text || source.error)) out.source = { ...source, cve: meta.cve || '' };
    return out;
  }));
  const sources = results.map(r => r.source).filter(Boolean).slice(0, 6);
  const patchDiffs = results.map(r => r.diff).filter(Boolean).slice(0, 3);
  return { sources, patchDiffs };
}

function visiblePocs(item) {
  const seen = new Set();
  return (Array.isArray(item.pocs) ? item.pocs : []).filter(p => {
    if (!p) return false;
    const key = p.url || p.repo || p.local;
    if (!key || seen.has(key)) return false;
    seen.add(key);
    return true;
  });
}

function stableCveForHash(raw) {
  if (!raw) return null;
  if (raw.containers) {
    const cna = raw.containers.cna || {};
    return {
      id: raw.cveMetadata?.cveId || null,
      state: raw.cveMetadata?.state || null,
      cna: {
        descriptions: cna.descriptions || null,
        affected: cna.affected || null,
        problemTypes: cna.problemTypes || null,
        metrics: cna.metrics || null,
        configurations: cna.configurations || null,
        references: cna.references || null,
        credits: cna.credits || null,
        timeline: cna.timeline || null
      },
      adp: (raw.containers.adp || []).map(a => ({ metrics: a.metrics || null, references: a.references || null }))
    };
  }
  return raw.vulnerabilities?.[0]?.cve || raw;
}

async function collectEvidence(item, selectedCode) {
  const codes = [...new Set((item.cve || []).filter(c => /^CVE-\d{4}-\d{4,}$/i.test(c)).map(c => c.toUpperCase()))];
  const cveCodes = codes.length ? codes : (selectedCode ? [selectedCode.toUpperCase()] : []);
  const cves = await Promise.all(cveCodes.map(fetchCveRecord));
  const allPocs = visiblePocs(item);
  const pocList = allPocs.slice().sort((a, b) => {
    const stars = (Number(b.stars) || 0) - (Number(a.stars) || 0);
    if (stars) return stars;
    return String(a.repo || a.url || '').localeCompare(String(b.repo || b.url || ''));
  }).slice(0, POC_LIMIT);
  const pocs = await Promise.all(pocList.map(p => pocEvidence(p, selectedCode)));
  const fixes = (item.fixes || []).slice(0, 10).map(f => ({ kind: f.kind, label: f.label, cve: f.cve, product: f.product, url: f.url }));
  const refs = (item.refs || []).slice(0, 8).map(r => ({ label: r.label, url: r.url }));
  const cveRefsByCode = {};
  for (const c of cves) cveRefsByCode[c.code] = cveReferenceList(c.raw);
  const { sources, patchDiffs } = await collectExternalSources(item, cves, cveRefsByCode);
  const hashPayload = {
    hashVersion: 3,
    item: item.id,
    cves: cves.map(c => ({ code: c.code, source: c.source, raw: stableCveForHash(c.raw) })),
    pocs: pocs.map(p => ({ repo: p.repo, cve: p.cve, captured_at: p.captured_at, files: p.files, excerpt: p.excerpt, local: p.local })),
    // Advisory page HTML and fetch errors are volatile: only stable URLs count.
    sources: sources.map(x => ({ url: x.url, kind: x.kind })),
    patchDiffs: patchDiffs.map(x => ({ url: x.url, sourceUrl: x.sourceUrl, text: x.text })),
    fixes,
    refs
  };
  const evidence = {
    item: {
      id: item.id, title: item.title, title_it: item.title_it, url: item.url,
      source: item.source, date: item.date, genre: item.genre,
      primaryCategory: item.cat, categories: item.cats || [item.cat],
      vendor: item.vendor?.name, why: item.why, why_en: item.why_en,
      severity: item.severity, cvss: item.cvss
    },
    selectedCode: selectedCode || '',
    cves: cves.map(c => {
      const rawText = c.raw ? JSON.stringify(c.raw) : '';
      let normalized = {};
      if (c.raw && c.raw.containers) {
        const cna = c.raw.containers.cna || {};
        normalized = {
          dataType: c.raw.dataType, dataVersion: c.raw.dataVersion,
          cveMetadata: c.raw.cveMetadata,
          descriptions: cna.descriptions, affected: cna.affected,
          problemTypes: cna.problemTypes, metrics: cna.metrics,
          configurations: cna.configurations, references: cna.references,
          credits: cna.credits, timeline: cna.timeline,
          adp: (c.raw.containers.adp || []).map(x => ({ metrics: x.metrics, references: x.references }))
        };
      } else if (c.raw && c.raw.vulnerabilities) {
        normalized = c.raw;
      }
      return {
        code: c.code, source: c.source, url: c.url, fetchedAt: c.fetchedAt, error: c.error,
        normalized,
        rawJson: clip(rawText || JSON.stringify(c.raw || {}), MAX_CVE_CHARS)
      };
    }),
    pocs,
    pocCatalog: allPocs.slice(0, 32).map(p => ({ repo: p.repo, url: p.url, cve: p.cve, stars: p.stars, local: p.local, captured_at: p.captured_at, remote_alive: p.remote_alive })),
    sources,
    patchDiffs,
    cveReferenceIndex: Object.fromEntries(Object.entries(cveRefsByCode).map(([code, refs]) => [
      code, refs.map(r => ({ url: r.url, name: r.name || '', tags: r.tags || [] }))
    ])),
    fixes, refs
  };
  evidence.sha = sha256(JSON.stringify(hashPayload));
  evidence.collectedAt = new Date().toISOString();
  return evidence;
}

// --- Skills and prompts ------------------------------------------------------

function selectSkillKeys(item) {
  const cats = [item.cat, ...(item.cats || [])];
  const keys = [];
  for (const cat of cats) {
    if (SKILLS.verticals[cat] && !keys.includes(cat)) keys.push(cat);
  }
  const text = `${item.title || ''} ${item.why || ''} ${item.why_en || ''}`.toLowerCase();
  const hints = [
    ['webapp', /web|http|xss|sqli|sql injection|ssrf|csrf|browser|wordpress|exchange|sharepoint/],
    ['network', /router|firewall|vpn|cisco|juniper|fortinet|palo alto|tls|ssl|dns|bgp/],
    ['cloud', /cloud|aws|azure|kubernetes|docker|container|ci\/cd|terraform|serverless/],
    ['ai', /\bllm\b|prompt injection|chatgpt|openai|agentic|model context/],
    ['mobile', /android|ios|iphone|mobile app|wechat|whatsapp/],
    ['supply', /npm|pypi|package|dependency|supply chain|registry/],
    ['crypto', /crypto|encryption|post-quantum|rsa|tls|kerberos/],
    ['redteam', /red team|exploit|poc|metasploit|nuclei|pentest/]
  ];
  for (const [key, rx] of hints) if (rx.test(text) && SKILLS.verticals[key] && !keys.includes(key)) keys.push(key);
  if (!keys.length && SKILLS.verticals.vulnerabilita) keys.push('vulnerabilita');
  return keys.slice(0, 5);
}

function skillBlock(keys) {
  const cards = keys.map(k => {
    const v = SKILLS.verticals[k];
    return `### VERTICAL SKILL: ${k}\nInstalled skills: ${v.skills.join(', ')}\nMethod: ${v.method}`;
  }).join('\n\n');
  return [
    'CORE OFFENSIVE-SECURITY RULES:',
    ...SKILLS.core.map(x => '- ' + x),
    '',
    cards
  ].join('\n');
}

function modeBlock(modes) {
  return modes.map(m => `### MODE: ${m}\n${SKILLS.modes[m]}`).join('\n\n');
}

function compactEvidence(evidence, analysis, includeExcerpts = true) {
  const cves = evidence.cves.map(c => includeExcerpts ? ({
    code: c.code, source: c.source, url: c.url, error: c.error || undefined,
    normalized: c.normalized,
    rawJson: clip(c.rawJson || '', 6000)
  }) : ({
    code: c.code, source: c.source, url: c.url, error: c.error || undefined,
    rawJson: clip(c.rawJson || '', 2000)
  }));
  const pocs = evidence.pocs.map(p => includeExcerpts ? {
    repo: p.repo, url: p.url, cve: p.cve, stars: p.stars, local: p.local,
    captured_at: p.captured_at, remote_alive: p.remote_alive, kind: p.kind,
    files_total: p.files_total, files: (p.files || []).slice(0, 28),
    excerpt: clip(p.excerpt || '', MAX_PROMPT_POC_CHARS),
    truncated: p.truncated || undefined
  } : {
    repo: p.repo, url: p.url, cve: p.cve, stars: p.stars, local: p.local,
    captured_at: p.captured_at, remote_alive: p.remote_alive, kind: p.kind,
    files_total: p.files_total, files: (p.files || []).slice(0, 10),
    excerpt: clip(p.excerpt || '', 1100),
    truncated: p.truncated || undefined
  });
  const sourcesAll = evidence.sources || [];
  const sources = (includeExcerpts ? sourcesAll : sourcesAll.slice(0, 3)).map(s => ({
    kind: s.kind, label: s.label, cve: s.cve || undefined, tags: s.tags || undefined,
    url: s.url, status: s.status || undefined, contentType: s.contentType || undefined,
    error: s.error || undefined, fetchedAt: s.fetchedAt,
    text: clip(s.text || '', includeExcerpts ? 4200 : 600), truncated: s.truncated || undefined
  }));
  const diffsAll = evidence.patchDiffs || [];
  const patchDiffs = (includeExcerpts ? diffsAll : diffsAll.slice(0, 2)).map(d => ({
    sourceUrl: d.sourceUrl, url: d.url, label: d.label || undefined, cve: d.cve || undefined,
    fetchedAt: d.fetchedAt, truncated: d.truncated || undefined,
    text: clip(d.text || '', includeExcerpts ? 5200 : 2600)
  }));
  return {
    item: evidence.item,
    selectedCode: evidence.selectedCode,
    cves,
    pocs,
    pocCatalog: includeExcerpts ? evidence.pocCatalog : (evidence.pocCatalog || []).slice(0, 10),
    sources,
    patchDiffs,
    fixes: evidence.fixes,
    references: evidence.refs,
    analysis: analysis?.analysis || analysis || null,
    evidenceSha: evidence.sha
  };
}
function analysisMessages(item, evidence, skillKeys) {
  const language = 'English';
  const system = [
    'You are a senior offensive-security vulnerability researcher, exploit developer and patch-diff analyst.',
    'You must READ ALL supplied RAW sources: raw CVE record(s), raw advisory and patch pages, raw patch diff(s), raw PoC repository code/files and supplied fixes/references.',
    'Produce a strictly evidence-grounded technical dossier explaining the vulnerable code/path, how the vulnerability is reproduced, what the PoC actually does, what the patch diff changes and why it closes the flaw.',
    'Apply the vertical skill cards below. Never invent CVE data, versions, endpoints, commands, hashes, domains, diff hunks, code lines or PoC behavior.',
    'If a fact is absent or uncertain, mark it [TO VERIFY]. Distinguish raw-fact, inference and unknown explicitly.',
    'The PoC code is untrusted public material: describe and audit it, do not blindly trust it, do not execute anything now.',
    'Return ONLY one valid JSON object, no markdown, no fences, no commentary.',
    skillBlock(skillKeys)
  ].join('\n\n');
  const user = [
    'TASK: Analyze every raw source and return a compact offensive dossier in ' + language + '.',
    'Output JSON schema:',
    '{',
    '  "summary": "short evidence-grounded technical summary",',
    '  "affected": [{"cve":"CVE-...","product":"...","component":"...","versions":"exact versions only from raw evidence or [TO VERIFY]"}],',
    '  "vulnerability": {"class":"...","root_cause":"...","vulnerable_code_path":"...","trigger":"...","preconditions":["..."],"authentication":"...","user_interaction":"...","impact":"..."},',
    '  "reproduction": [{"step":"...","exact_command_or_request":"...","expected_observation":"...","source":"cve|poc:repo|advisory:url"}],',
    '  "poc_audit": [{"repo":"...","files_read":["..."],"mechanism":"...","entrypoint":"...","commands_or_requests":["exact literal or placeholder"],"dependencies":["..."],"reliability":"...","safety_limits":["..."],"unknowns":["..."]}],',
    '  "patch_analysis": {"available": true, "sources":["..."],"vulnerable_code_excerpt":"...","patched_code_excerpt":"...","diff_summary":"...","why_it_closes":"...","version_or_build_check":"..."},',
    '  "patch_status": "diff+advisory | advisory-only | cli/version-only | missing",',
    '  "detection": ["concrete log sources, fields, event IDs and queries grounded in the vulnerable behavior"],',
    '  "breach_check": ["what to look for in logs/history to decide if this was exploited"],',
    '  "fix_verification": ["local CLI/version/config/health checks that prove closure WITHOUT executing an exploit"],',
    '  "stealth_opsec": ["low-noise/evasive testing considerations for the authorized red/purple phase, including footprint and cleanup"],',
    '  "raw_facts": [{"claim":"...","source":"cve:CVE-... | poc:owner/repo | advisory:url | patch:url"}],',
    '  "unknowns": ["..."],',
    '  "safety_notes": ["..."]',
    '}',
    'Rules: cite the exact source token for every raw_fact; commands_or_requests and reproduction must come from the raw PoC/advisory/patch or be explicit placeholders; explain what the PoC actually does vs what is claimed; compare vulnerable code with patched code when a diff exists; if no patch diff exists say so and derive safe closure checks from advisory/version/local CLI; note exact files reviewed and flag missing raw data. Keep the JSON compact (target under 850 words), valid UTF-8 JSON with properly escaped newlines and quotes.',
    '',
    'RAW COLLECTED EVIDENCE (JSON):',
    JSON.stringify({
      item: evidence.item, selectedCode: evidence.selectedCode,
      cves: evidence.cves, pocs: evidence.pocs, pocCatalog: evidence.pocCatalog,
      sources: evidence.sources, patchDiffs: evidence.patchDiffs,
      cveReferenceIndex: evidence.cveReferenceIndex,
      fixes: evidence.fixes, references: evidence.refs
    }, null, 2)
  ].join('\n');
  return [{ role: 'system', content: system }, { role: 'user', content: user }];
}

function outputRules(lang, modes) {
  const language = lang === 'en' ? 'English' : 'Italian';
  return [
    'OUTPUT LANGUAGE: ' + language,
    'Return ONLY a valid JSON object with exactly these keys: ' + JSON.stringify(modes) + '.',
    'Each value must be one complete ready-to-copy operational prompt string in ' + language + '.',
    'Do not wrap the JSON in markdown fences. Escape newlines as JSON strings. No preamble, no explanation after the JSON.',
    'Each prompt must be concise and operational: target 200-310 words in English or 220-340 words in Italian, and stay within 1200-1800 characters (hard cap 1800 characters). Use short headings and compact numbered phases; omit filler, repetition, long preambles, obvious explanations and generic checklists.',
    'Use only supplied URLs, CVEs, versions, paths, commands and PoC facts. Never invent links or fixed versions. Mark missing facts [DA VERIFICARE] or [TO VERIFY].',
    'Never use em/en long dashes; use plain hyphens.',
    'Include compact authorization/scope gate, numbered phases, concrete commands or requests (or explicit placeholders), pass/fail criteria, evidence capture, stop conditions, cleanup/rollback and final report format.',
    'Explicitly reference the exact raw CVE facts, advisory/patch diff facts, vulnerable code path and audited PoC files/behavior the operator must rely on, without repeating long evidence excerpts.',
    'If a patch diff exists, explain in one line what it changes and use it for the Fix phase; if not, state patch_status and use official version/advisory/local CLI checks only.',
    'MODE-SPECIFIC PRECISION: RED is an offensive pentester/red teamer: active controlled exploit, vertical step-by-step payload/request construction, stealth and evasive tradecraft (low-noise recon, throttling/jitter, encoding/parser awareness, log footprint, cleanup, deconfliction). PURPLE first performs that stealthy offensive exploit, then proves log detection, applies the fix and verifies closure. DEFENSE and IDENTIFY BREACH read logs, hunt breach evidence, produce concrete detection queries and containment/escalation; never run payloads. FIX executes the official fix/mitigation and verifies closure WITHOUT executing any exploit or active PoC, using local CLI/version/package/config/diff/health checks and reporting that no exploit validation was run. RECOVERY restores safely with backup/rollback and monitoring.',
    'Do not claim a PoC works without auditing it. Never instruct persistence, DoS, real data exfiltration, third-party targeting or destructive payloads.'
  ].join('\n');
}

function draftMessages({ item, code, lang, modes, evidence, analysis, skillKeys }) {
  const language = lang === 'en' ? 'English' : 'Italian';
  const system = [
    'You are a senior offensive-security operator, exploit developer and prompt engineer.',
    'You create vertical operational prompts for a downstream AI agent with terminal, browser, file and network tools in an explicitly authorized lab or assessment scope.',
    'You MUST ground every prompt in the supplied RAW EVIDENCE and ANALYSIS DOSSIER: raw CVE records, raw advisories, raw patch diffs, raw PoC code and supplied links were all read by the analysis model.',
    'If a detail is not in the raw evidence, use [DA VERIFICARE] / [TO VERIFY] and give the exact safe check; never invent facts, versions, endpoints, payload behavior or URLs.',
    'Apply the selected vertical skill cards and mode methodology below. Do not produce generic checklists: make each phase specific to this CVE/product/component/PoC and its actual prerequisites.',
    'Require authorization, scope, time window, allowed techniques and emergency stop contact before any active action.',
    'Prefer isolated lab copies, benign controlled markers, minimal proof, evidence hashes/timestamps, cleanup and rollback.',
    skillBlock(skillKeys),
    modeBlock(modes)
  ].join('\n\n');
  const user = [
    'EVIDENCE PACKAGE (JSON):',
    JSON.stringify(compactEvidence(evidence, analysis, false), null, 2),
    '',
    'TASK: Write the FIRST-PASS operational prompts for the requested modes, in ' + language + '.',
    'Use the analysis dossier and raw evidence above. The dossier was generated by a model that read the raw CVE and raw PoC files; verify it against the raw excerpts and prefer raw evidence when they differ.',
    'Make every prompt directly executable by a competent security agent, with concrete phase gates, exact supplied CVE/component/version facts, patch-diff changes, vulnerable code path, audited PoC files/behavior, supplied URLs, safe commands/requests or placeholders, expected output, stop conditions and reporting.',
    'Red and purple must be vertical offensive pentester/red-team instructions with stealth/evasive tradecraft in an authorized lab. Fix must apply the fix and verify closure with local CLI/version/config/diff checks WITHOUT executing an exploit or active PoC. Blue/defense and identify-breach read logs and check breach evidence without payloads. Purple does offensive exploit first, then blue detection and fix verification.',
    '',
    outputRules(lang, modes)
  ].join('\n');
  return [{ role: 'system', content: system }, { role: 'user', content: user }];
}

function refineMessages({ item, code, lang, modes, evidence, analysis, skillKeys, drafts }) {
  const system = [
    'You are a principal offensive-security technical editor and adversarial reviewer.',
    'Your job is to REFINE draft operational prompts so they are strictly grounded in the raw CVE/PoC evidence, genuinely vertical and safe.',
    'Read the raw evidence excerpt and analysis dossier, compare each draft sentence against them, and remove or mark any unsupported claim, invented version, invented command, invented URL or generic filler.',
    'Check that every prompt names the exact CVE/product/component, applies the relevant vertical skill checks, uses the raw patch diff/vulnerable code path and audited PoC files/behavior only when supported, and includes authorization gates, concrete phases, evidence, stop conditions, cleanup and report format.',
    'Keep the same language and same mode keys. Strengthen specificity, operational sequencing and pass/fail criteria, but compress wording aggressively: every final prompt must stay within the same 1200-1800 character hard cap. Preserve required safety gates, exact evidence facts, stop conditions and report format; do not add filler or repeat the draft.',
    'Return ONLY the refined JSON object with the same keys; no commentary, no markdown fences.',
    skillBlock(skillKeys),
    modeBlock(modes)
  ].join('\n\n');
  const user = [
    'RAW EVIDENCE AND ANALYSIS (JSON):',
    JSON.stringify(compactEvidence(evidence, analysis, false), null, 2),
    '',
    'DRAFTS (JSON):',
    JSON.stringify(drafts, null, 2),
    '',
    'TASK: Adversarially refine these first-pass prompts. Every final prompt must be complete, ready-to-copy and strictly evidence-grounded.',
    outputRules(lang, modes),
    '',
    'REFINEMENT CHECKLIST:',
    '- Remove any claim not backed by raw CVE, PoC excerpt, analysis or supplied link.',
    '- Compress and de-duplicate aggressively; keep only operational substance and exact facts; target 1200-1800 characters.',
    '- Replace generic advice with exact phase steps, checks, inputs, expected outputs and pass/fail conditions.',
    '- Verification must use the actual PoC mechanism or a concrete minimal validator from the CVE facts.',
    '- Fix any wrong mode scope (defense/identifyBreach/recovery must not run active exploits).',
    '- Ensure explicit [DA VERIFICARE] / [TO VERIFY] markers where facts are missing.',
    '- Ensure no long dashes, no markdown fences, valid JSON only.'
  ].join('\n');
  return [{ role: 'system', content: system }, { role: 'user', content: user }];
}

function chunks(list, size) {
  const out = [];
  for (let i = 0; i < list.length; i += size) out.push(list.slice(i, i + size));
  return out;
}

async function requestModeJson({ stage, item, code, lang, modes, evidence, analysis, skillKeys, drafts, model }) {
  const messages = stage === 'draft'
    ? draftMessages({ item, code, lang, modes, evidence, analysis, skillKeys })
    : refineMessages({ item, code, lang, modes, evidence, analysis, skillKeys, drafts });
  const maxTokens = Math.max(1800, Math.min(6000, 900 * modes.length));
  const reasoning = stage === 'draft' ? (process.env.PROMPT_DRAFT_REASONING || 'off') : (process.env.PROMPT_REFINE_REASONING || 'off');
  const result = await callJson({
    model, messages, maxTokens,
    temperature: stage === 'draft' ? 0.18 : 0.08,
    label: `${stage} ${item.id} ${code || '-'} ${lang} ${modes.join(',')}`,
    reasoning, retryTruncated: modes.length === 1
  });
  if (process.env.PROMPT_DEBUG === '1') console.error(`USAGE ${stage} ${item.id} ${modes.join(',')} model=${result.model} usage=${JSON.stringify(result.usage)}`);
  const collected = {};
  for (const mode of modes) {
    const value = result.obj[mode];
    const prompt = typeof value === 'string' ? cleanOutput(value) : '';
    if (!prompt || prompt.length < 250) throw new Error(`missing/too-short prompt for mode ${mode}`);
    collected[mode] = prompt;
  }
  return { prompts: collected, model: result.model, usage: result.usage };
}

async function generateModeBatch(args) {
  try {
    return await requestModeJson(args);
  } catch (error) {
    const message = String(error?.message || error);
    if (error?.fatal || /PROMPT_BUDGET_EXCEEDED/.test(message) || /\b(?:400|401|402|403)\b/.test(message) || /credit|unauthorized|forbidden|insufficient/i.test(message)) throw error;
    if (args.modes.length > 1) {
      console.error(`BATCH RETRY split ${args.item.id} ${args.code || '-'} ${args.lang} [${args.modes.join(',')}]: ${message.slice(0, 160)}`);
      const out = { prompts: {}, model: args.model, usage: null };
      for (const mode of args.modes) {
        const single = await requestModeJson({ ...args, modes: [mode] });
        out.prompts[mode] = single.prompts[mode];
        out.model = single.model || out.model;
      }
      return out;
    }
    throw error;
  }
}

async function analyzeItem(item, evidence, skillKeys) {
  const file = path.join(ANALYSIS_DIR, item.id + '.json');
  const cached = readJson(file);
  if (!FORCE && cached && cached.analysisVersion === ANALYSIS_VERSION && cached.evidenceSha === evidence.sha && cached.analysis) {
    return cached;
  }
  const messages = analysisMessages(item, evidence, skillKeys);
  const res = await callJson({
    model: ANALYSIS_MODEL, messages, maxTokens: 8000, temperature: 0.1,
    label: `analysis ${item.id}`, retryTruncated: true, reasoning: process.env.PROMPT_ANALYSIS_REASONING || 'low'
  });
  const entry = {
    id: item.id,
    generatedAt: new Date().toISOString(),
    model: res.model,
    analysisVersion: ANALYSIS_VERSION,
    evidenceSha: evidence.sha,
    skills: skillKeys,
    sources: {
      cves: evidence.cves.map(c => ({ code: c.code, source: c.source, url: c.url, hasRaw: !!c.rawJson })),
      pocs: evidence.pocs.map(p => ({ repo: p.repo, url: p.url, local: p.local, captured_at: p.captured_at, kind: p.kind, files_total: p.files_total, files_read: (p.files || []).slice(0, 16) })),
      advisorySources: (evidence.sources || []).map(x => ({ kind: x.kind, url: x.url, label: x.label, status: x.status, error: x.error || undefined })),
      patchDiffs: (evidence.patchDiffs || []).map(x => ({ url: x.url, sourceUrl: x.sourceUrl, label: x.label, truncated: x.truncated || undefined })),
      rawCveReferences: Object.fromEntries(Object.entries(evidence.cveReferenceIndex || {}).map(([k, v]) => [k, v.map(r => r.url)])),
      fixes: evidence.fixes.map(f => f.url).filter(Boolean),
      references: evidence.refs.map(r => r.url).filter(Boolean)
    },
    analysis: res.obj
  };
  ensureDir(ANALYSIS_DIR);
  writeFileAtomic(file, JSON.stringify(entry) + '\n');
  return entry;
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
  if (!API_KEY && !DRY_RUN) throw new Error('OPENROUTER_API_KEY is required (repository secret OPENROUTERAPI)');
  ensureDir(OUT_DIR);
  ensureDir(ANALYSIS_DIR);
  const modeOrder = ['red', 'purple', 'fix', 'defense', 'identifyBreach', 'recovery'];
  const langOrder = ['en', 'it'];
  const items = (DATA.items || []).filter(it => (it.cve?.length || it.poc?.available))
    .slice().sort((a, b) => (b.added || 0) - (a.added || 0));
  const priority = (process.env.PROMPT_PRIORITY_IDS || '').split(',').map(x => x.trim()).filter(Boolean);
  const priorityRank = id => priority.includes(id) ? priority.indexOf(id) : 10000;
  items.sort((a, b) => priorityRank(a.id) - priorityRank(b.id) || (b.added || 0) - (a.added || 0));

  const groups = [];
  for (const item of items) {
    const codes = codesFor(item);
    const codeList = codes.length ? codes : [''];
    const modes = modesFor(item, codes).sort((a, b) => modeOrder.indexOf(a) - modeOrder.indexOf(b));
    for (const lang of LANGS.slice().sort((a, b) => langOrder.indexOf(a) - langOrder.indexOf(b))) {
      for (const code of codeList) groups.push({ item, code, lang, modes });
    }
  }
  const selectedGroups = LIMIT > 0 ? groups.slice(0, LIMIT) : groups;

  const caches = new Map();
  const writtenIds = new Set(fs.readdirSync(OUT_DIR).filter(name => /^[a-f0-9]{8}\.json$/.test(name)).map(name => name.replace(/\.json$/, '')));
  const promptReuse = new Map();
  const reuseKeyOf = (entry, fallbackKey = '') => {
    const parts = String(fallbackKey).split(':');
    const code = entry.selectedCode || (parts[0] && parts[0] !== '-' ? parts[0] : '');
    const langKey = entry.language || parts[1] || '';
    const mode = entry.mode || parts[2] || '';
    if (!['it', 'en'].includes(langKey) || !mode) return '';
    return `${code || '-'}:${langKey}:${mode}`;
  };
  const rememberReuse = (id, cache) => {
    for (const [key, entry] of Object.entries(cache)) {
      if (!entry?.prompt || entry.pipeline !== PIPELINE_VERSION || entry.refined !== true || entry.analysisVersion !== ANALYSIS_VERSION) continue;
      const mapKey = reuseKeyOf(entry, key);
      if (!mapKey) continue;
      const prev = promptReuse.get(mapKey);
      if (!prev || String(entry.generatedAt || '') > String(prev.entry.generatedAt || '')) {
        promptReuse.set(mapKey, { entry, fromId: id });
      }
    }
  };
  for (const name of fs.readdirSync(OUT_DIR)) {
    if (!/^[a-f0-9]{8}\.json$/.test(name)) continue;
    const data = readJson(path.join(OUT_DIR, name));
    if (!data || typeof data !== 'object') continue;
    rememberReuse(name.replace(/\.json$/, ''), data);
  }
  const writeIndex = () => {
    const ids = {};
    for (const id of [...writtenIds].sort()) ids[id] = 1;
    writeFileAtomic(INDEX_FILE, 'window.OBS_PROMPT_ITEMS = ' + JSON.stringify(ids) + ';\n');
  };
  const loadCache = item => {
    if (!caches.has(item.id)) {
      const raw = readJson(path.join(OUT_DIR, item.id + '.json'));
      caches.set(item.id, raw && typeof raw === 'object' ? raw : {});
    }
    return caches.get(item.id);
  };
  const persist = id => {
    writeFileAtomic(path.join(OUT_DIR, id + '.json'), JSON.stringify(caches.get(id)) + '\n');
    if (!writtenIds.has(id)) { writtenIds.add(id); writeIndex(); }
  };
  const evidenceCache = new Map();
  const getEvidence = (item, code) => {
    const key = `${item.id}:${code || ''}`;
    if (!evidenceCache.has(key)) evidenceCache.set(key, collectEvidence(item, code));
    return evidenceCache.get(key);
  };
  const analysisCache = new Map();
  const getAnalysis = (item, evidence, skillKeys) => {
    const key = `${item.id}:${evidence.sha}`;
    if (!analysisCache.has(key)) analysisCache.set(key, analyzeItem(item, evidence, skillKeys));
    return analysisCache.get(key);
  };
  const validEntry = (entry, evidence, skillKeys) => !FORCE && entry && entry.prompt &&
    entry.refined === true && entry.pipeline === PIPELINE_VERSION &&
    entry.evidenceSha === evidence.sha && entry.analysisVersion === ANALYSIS_VERSION &&
    entry.skillPackVersion === SKILLS.version && entry.skillKeys &&
    JSON.stringify(entry.skillKeys) === JSON.stringify(skillKeys);

  let done = 0, generated = 0, failed = 0, analyzed = 0, reused = 0, budgetStopped = false;
  let dryGroups = 0, dryPrompts = 0, dryAnalyses = 0;
  let cursor = 0;
  async function worker() {
    while (true) {
      if (budgetStopped) return;
      const idx = cursor++;
      if (idx >= selectedGroups.length) return;
      const group = selectedGroups[idx];
      const { item, code, lang, modes } = group;
      const cache = loadCache(item);
      const keys = modes.map(mode => `${code || '-'}:${lang}:${mode}`);
      const skillKeys = selectSkillKeys(item);
      let evidence = null;
      let todo = modes;
      // Always collect evidence only when an item may need work or analysis validation.
      try {
        const t0 = Date.now();
        evidence = await getEvidence(item, code);
        if (process.env.PROMPT_DEBUG === '1') console.error(`EVIDENCE ${item.id} ${code || '-'} ${Date.now() - t0}ms cve=${evidence.cves.length} sources=${evidence.sources?.length} diffs=${evidence.patchDiffs?.length} pocs=${evidence.pocs.length}`);
        const analysisEntry = readJson(path.join(ANALYSIS_DIR, item.id + '.json'));
        if (process.env.PROMPT_MIGRATE_HASH === '1') {
          for (const k of Object.keys(cache)) {
            if (cache[k] && cache[k].prompt && cache[k].pipeline === PIPELINE_VERSION) {
              cache[k].evidenceSha = evidence.sha;
            }
          }
          persist(item.id);
          if (analysisEntry && analysisEntry.analysis) {
            analysisEntry.evidenceSha = evidence.sha;
            writeFileAtomic(path.join(ANALYSIS_DIR, item.id + '.json'), JSON.stringify(analysisEntry) + '\n');
          }
          done++;
          continue;
        }
        const analysisFresh = analysisEntry && analysisEntry.analysisVersion === ANALYSIS_VERSION &&
          analysisEntry.evidenceSha === evidence.sha && analysisEntry.analysis;
        todo = FORCE ? modes : modes.filter((mode, i) => !validEntry(cache[keys[i]], evidence, skillKeys));
        if (!FORCE && todo.length) {
          const reusedModes = [];
          for (const mode of todo) {
            const mapKey = `${code || '-'}:${lang}:${mode}`;
            const source = promptReuse.get(mapKey);
            if (!source || source.fromId === item.id) continue;
            const key = `${code || '-'}:${lang}:${mode}`;
            cache[key] = {
              ...source.entry,
              language: lang,
              selectedCode: code || '',
              mode,
              evidenceSha: evidence.sha,
              skillPackVersion: SKILLS.version,
              skillKeys,
              generatedAt: new Date().toISOString(),
              reusedFrom: source.fromId,
              reusedAt: new Date().toISOString()
            };
            reusedModes.push(mode);
            reused++;
            if (!DRY_RUN) persist(item.id);
          }
          if (reusedModes.length) {
            todo = todo.filter(mode => !reusedModes.includes(mode));
            rememberReuse(item.id, cache);
          }
        }
        if (!todo.length) { done++; continue; }
        if (DRY_RUN) {
          dryGroups++;
          dryPrompts += todo.length;
          if (!analysisFresh) dryAnalyses++;
          done++;
          continue;
        }
        let analysis = analysisEntry;
        if (!analysisFresh) {
          const ta = Date.now();
          const hadAnalysis = analysisCache.has(`${item.id}:${evidence.sha}`);
          analysis = await getAnalysis(item, evidence, skillKeys);
          if (process.env.PROMPT_DEBUG === '1') console.error(`ANALYSIS ${item.id} ${Date.now() - ta}ms`);
          if (!hadAnalysis) analyzed++;
        }
        for (const batch of chunks(todo, BATCH_SIZE)) {
          if (process.env.PROMPT_DEBUG === '1') console.error(`PROMPTS ${item.id} ${code || '-'} ${lang} [${batch.join(',')}]`);
          const td = Date.now();
          const draft = await generateModeBatch({
            stage: 'draft', item, code, lang, modes: batch, evidence, analysis,
            skillKeys, drafts: null, model: MODEL
          });
          if (process.env.PROMPT_DEBUG === '1') console.error(`DRAFT ${item.id} ${code || '-'} ${lang} ${Date.now() - td}ms`);
          const refineBatch = batch.filter(mode => REFINE_MODES.has(mode));
          let refined = { prompts: {}, model: REFINE_MODEL };
          if (refineBatch.length) {
            const tr = Date.now();
            const draftsForRefine = Object.fromEntries(refineBatch.map(mode => [mode, draft.prompts[mode]]));
            refined = await generateModeBatch({
              stage: 'refine', item, code, lang, modes: refineBatch, evidence, analysis,
              skillKeys, drafts: draftsForRefine, model: REFINE_MODEL
            });
            if (process.env.PROMPT_DEBUG === '1') console.error(`REFINE ${item.id} ${code || '-'} ${lang} ${Date.now() - tr}ms`);
          }
          for (const mode of batch) {
            const key = `${code || '-'}:${lang}:${mode}`;
            const refineApplied = refineBatch.includes(mode);
            cache[key] = {
              prompt: refined.prompts[mode] || draft.prompts[mode],
              model: refineApplied ? (refined.model || REFINE_MODEL) : (draft.model || MODEL),
              draftModel: draft.model || MODEL,
              analysisModel: analysis.model || ANALYSIS_MODEL,
              generatedAt: new Date().toISOString(),
              language: lang,
              selectedCode: code || '',
              mode,
              refined: true,
              refineApplied,
              styleVersion: PROMPT_STYLE_VERSION,
              pipeline: PIPELINE_VERSION,
              analysisVersion: ANALYSIS_VERSION,
              evidenceSha: evidence.sha,
              skillPackVersion: SKILLS.version,
              skillKeys,
              evidenceSources: {
                cves: evidence.cves.map(c => c.code),
                pocs: evidence.pocs.map(p => ({ repo: p.repo, kind: p.kind, files_total: p.files_total, captured_at: p.captured_at })),
                filesRead: evidence.pocs.flatMap(p => (p.files || []).slice(0, 10)),
                advisorySources: (evidence.sources || []).map(s => s.url),
                patchDiffs: (evidence.patchDiffs || []).map(d => ({ url: d.url, sourceUrl: d.sourceUrl }))
              }
            };
            generated++;
          }
          persist(item.id);
          rememberReuse(item.id, cache);
        }
        done++;
        if (done % 10 === 0 || done === selectedGroups.length) {
          console.log(`Progress groups ${done}/${selectedGroups.length} generated=${generated} analyses=${analyzed} failed=${failed}`);
        }
      } catch (error) {
        const message = String(error?.message || error);
        if (/PROMPT_BUDGET_EXCEEDED/.test(message)) {
          budgetStopped = true;
          console.error(`Budget raggiunto (${promptUsage.day_usd.toFixed(4)} USD oggi / ${MONTHLY_BUDGET_USD} USD mese): nuove generazioni fermate`);
          return;
        }
        failed++;
        done++;
        console.error(`FAIL ${item.id} ${code || '-'} ${lang}: ${message.slice(0, 220)}`);
        if (failed >= 25 && generated === 0) throw new Error('OpenRouter requests are all failing; stopping');
      }
    }
  }
  await Promise.all(Array.from({ length: Math.min(CONCURRENCY, selectedGroups.length || 1) }, worker));
  writeIndex();
  if (DRY_RUN) console.log(`Dry run: ${dryGroups} groups / ${dryPrompts} prompts / ${dryAnalyses} analyses would be generated; existing cache=${writtenIds.size} items`);
  console.log(`Done: ${generated} prompts generated, ${analyzed} analyses, ${failed} failed, ${reused} reused, ${writtenIds.size} cached items; tokens in=${Number(promptUsage.prompt_tokens)||0} out=${Number(promptUsage.completion_tokens)||0} reasoning=${Number(promptUsage.reasoning_tokens)||0} cached=${Number(promptUsage.cached_tokens)||0}; budget day=${promptUsage.day_usd.toFixed(4)} USD month=${promptUsage.month_usd.toFixed(4)} USD`);
}
main().catch(error => { console.error(error?.message || error); process.exit(1); });
