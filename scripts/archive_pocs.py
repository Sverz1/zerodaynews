#!/usr/bin/env python3
"""Scarica e conserva le PoC pubbliche e genera l'archivio Markdown indicizzato.

- salva uno snapshot ZIP di ogni repository PoC pubblico in archive/pocs/
- se il repository remoto viene rimosso, mantiene la copia locale e lo segnala
- aggiorna data.js con i riferimenti locali e la data di cattura
- genera archive/news/index.md e i file giornalieri Markdown
"""
from __future__ import annotations
import concurrent.futures
import datetime
import hashlib
import html
import json
import os
import re
import secrets
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data.js"
ARCHIVE_DIR = ROOT / "archive"
POC_DIR = ARCHIVE_DIR / "pocs"
INDEX_FILE = POC_DIR / "index.json"
NEWS_DIR = ARCHIVE_DIR / "news"
NOW_UTC = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
TODAY = NOW_UTC.date().isoformat()
CAPTURE_TS = NOW_UTC.isoformat().replace("+00:00", "Z")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
MAX_ZIP_BYTES = 512 * 1024
MAX_TEXT_BYTES = 512 * 1024
ORIGIN_RANK = {"PoC-in-GitHub": 0, "GitHub Search": 1, "GitLab": 2, "Exploit-DB": 3, "NVD": 4}


def read_data():
    raw = DATA.read_text(encoding="utf-8")
    marker = "window.OBS_DATA = "
    i = raw.index(marker)
    prefix = raw[: i + len(marker)]
    return prefix, json.loads(raw[i + len(marker) :].rstrip().rstrip(";"))


def write_data(prefix, data):
    tmp = DATA.with_name(DATA.name + f".{os.getpid()}.tmp")
    tmp.write_text(prefix + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    os.replace(tmp, DATA)


def load_index():
    try:
        return json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_index(index):
    POC_DIR.mkdir(parents=True, exist_ok=True)
    tmp = INDEX_FILE.with_name(INDEX_FILE.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(index, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, INDEX_FILE)


def github_parts(url):
    if not isinstance(url, str):
        return None
    try:
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or u.hostname != "github.com" or u.username or u.password:
            return None
        parts = [p for p in u.path.split("/") if p]
        if len(parts) != 2:
            return None
        owner, repo = parts
        repo = repo[:-4] if repo.endswith(".git") else repo
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", owner) or not re.fullmatch(r"[A-Za-z0-9_.-]+", repo):
            return None
        return owner, repo
    except Exception:
        return None


def local_rel(owner, repo):
    safe_owner = re.sub(r"[^A-Za-z0-9._-]+", "-", owner)[:100]
    safe_repo = re.sub(r"[^A-Za-z0-9._-]+", "-", repo)[:120]
    return f"archive/pocs/{safe_owner}/{safe_repo}.zip"


def gitlab_path(url):
    if not isinstance(url, str):
        return None
    try:
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or u.hostname != "gitlab.com" or u.username or u.password:
            return None
        parts = [p for p in u.path.split("/") if p]
        if not parts:
            return None
        clean = []
        for part in parts:
            if part == "-":
                break
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", part):
                return None
            clean.append(part)
        if not clean:
            return None
        return "/".join(clean)
    except Exception:
        return None


def exploitdb_id(url):
    if not isinstance(url, str):
        return None
    try:
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or u.hostname not in ("exploit-db.com", "www.exploit-db.com") or u.username or u.password:
            return None
        m = re.fullmatch(r"/exploits/(\d+)/?", u.path)
        return m.group(1) if m else None
    except Exception:
        return None


def poc_url_valid(url):
    if not isinstance(url, str):
        return False
    try:
        u = urllib.parse.urlsplit(url)
        return (u.scheme == "https" and bool(u.hostname) and not u.username and not u.password
                and not u.port and len(url) <= 2048)
    except Exception:
        return False


def default_local_rel(url):
    gh = github_parts(url)
    if gh:
        return local_rel(*gh)
    gl = gitlab_path(url)
    if gl:
        safe = re.sub(r"[^A-Za-z0-9._-]+", "-", gl.replace("/", "__"))[:180]
        return f"archive/pocs/gitlab/{safe}.zip"
    eid = exploitdb_id(url)
    if eid:
        return f"archive/pocs/exploitdb/EDB-{eid}.md"
    import hashlib as _hashlib
    digest = _hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
    return f"archive/pocs/refs/{digest}.md"


def remote_alive(url):
    """HEAD/GET sulla pagina GitHub: 404/410 = rimosso; errori di rete = non dichiarare morto."""
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=10) as response:
            return 200 <= response.status < 400 or response.status in (401, 403, 405, 429)
    except urllib.error.HTTPError as error:
        if error.code in (404, 410, 451):
            return False
        if error.code in (401, 403, 405, 429):
            return True
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=10) as response:
                return 200 <= response.status < 400
        except urllib.error.HTTPError as error2:
            return error2.code not in (404, 410, 451)
        except Exception:
            return True
    except Exception:
        return True


def download_zip(url, destination):
    """Salva lo snapshot ZIP di un repository GitHub o GitLab entro il limite locale."""
    destination = ROOT / destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    kit = github_parts(url)
    if kit:
        owner, repo = kit
        zip_url = f"https://github.com/{owner}/{repo}/archive/HEAD.zip"
    else:
        gl = gitlab_path(url)
        if not gl:
            return False, "URL repository non valido"
        zip_url = f"https://gitlab.com/{gl}/-/archive/HEAD/HEAD.zip"
    tmp = destination.with_name(destination.name + f".{os.getpid()}.part")
    try:
        req = urllib.request.Request(zip_url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as response:
            total = 0
            with open(tmp, "wb") as out:
                while True:
                    chunk = response.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_ZIP_BYTES:
                        raise ValueError("snapshot zip oltre il limite locale")
                    out.write(chunk)
        if tmp.stat().st_size < 20:
            raise ValueError("snapshot vuoto")
        os.replace(tmp, destination)
        return True, ""
    except Exception as error:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        return False, str(error)[:160]


def download_readme(url, destination, label=""):
    """Per repository grandi conserva almeno README e metadati locali."""
    destination = ROOT / destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    candidates = []
    gh = github_parts(url)
    if gh:
        owner, repo = gh
        label = label or f"{owner}/{repo}"
        candidates = [
            f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/README.md",
            f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/readme.md",
            f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/README.rst",
        ]
    else:
        gl = gitlab_path(url)
        if gl:
            label = label or gl
            candidates = [
                f"https://gitlab.com/{gl}/-/raw/HEAD/README.md",
                f"https://gitlab.com/{gl}/-/raw/HEAD/readme.md",
                f"https://gitlab.com/{gl}/-/raw/HEAD/README.rst",
            ]
    body = ""
    for raw_url in candidates:
        try:
            req = urllib.request.Request(raw_url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=15) as response:
                text = response.read(2048 * 1024).decode("utf-8", "replace")
            if text.strip():
                body = text.strip()
                break
        except Exception:
            continue
    header = [f"# Snapshot locale PoC · {label}", "", f"- URL originale: {url}", f"- Preso il: {TODAY}", "- Tipo: README / metadati (repository oltre il limite ZIP locale)", ""]
    if body:
        header += ["## README", "", body, ""]
    else:
        header += ["README non disponibile al momento della cattura; resta il riferimento al repository originale.", ""]
    destination.write_text("\n".join(header), encoding="utf-8")
    return True


def _save_text_snapshot(destination, title, url, body, kind):
    destination = ROOT / destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    header = [
        f"# Snapshot locale PoC · {title or url}",
        "",
        f"- URL originale: {url}",
        f"- Preso il: {TODAY}",
        f"- Tipo: {kind}",
        "",
    ]
    destination.write_text("\n".join(header) + (body or "") + "\n", encoding="utf-8")
    return True


def download_exploitdb(url, destination):
    eid = exploitdb_id(url)
    if not eid:
        return False, "URL Exploit-DB non valido"
    try:
        req = urllib.request.Request(f"https://www.exploit-db.com/download/{eid}", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=25) as response:
            raw = response.read(MAX_TEXT_BYTES)
        text = raw.decode("utf-8", "replace").strip()
        if not text:
            raise ValueError("exploit vuoto")
        _save_text_snapshot(destination, f"Exploit-DB {eid}", url, "```\n" + text + "\n```", "Exploit-DB raw download")
        return True, ""
    except Exception as error:
        return False, str(error)[:160]


def download_web_snapshot(url, destination, title=""):
    body = ""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html, text/plain, application/json, */*"})
        with urllib.request.urlopen(req, timeout=20) as response:
            ctype = (response.headers.get("Content-Type") or "").lower()
            raw = response.read(MAX_TEXT_BYTES)
        text = raw.decode("utf-8", "replace")
        if "html" in ctype or "<html" in text[:500].lower():
            text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", text)
            text = re.sub(r"(?s)<[^>]+>", " ", text)
            text = html.unescape(text)
            text = re.sub(r"\s+", " ", text).strip()
        else:
            text = text.strip()
        body = text[:30000]
        note = "Snapshot testuale della pagina"
    except Exception as error:
        note = f"Pagina non scaricabile al momento ({str(error)[:100]}); resta il riferimento originale."
    _save_text_snapshot(destination, title or url, url, body, note)
    return True, ""


def local_md_rel(owner, repo):
    return local_rel(owner, repo)[:-4] + ".md"

def capture_timestamp(path, recorded=""):
    """Restituisce un timestamp UTC con giorno e ora per la copia locale."""
    recorded = (recorded or "").strip()
    if len(recorded) > 10:
        return recorded
    try:
        mtime = datetime.datetime.fromtimestamp(path.stat().st_mtime, datetime.timezone.utc)
    except OSError:
        return recorded or CAPTURE_TS
    if len(recorded) == 10:
        return f"{recorded}{mtime.strftime('T%H:%M:%SZ')}"
    return mtime.replace(microsecond=0).isoformat().replace("+00:00", "Z")



def md_escape(value):
    return str(value or "").replace("\n", " ").replace("|", "\\|").strip()


def md_link(text, url):
    if not url:
        return md_escape(text)
    return f"[{md_escape(text)}]({url})"


def local_md_path(local):
    if not local:
        return ""
    return "../" + local.removeprefix("archive/")


def render_markdown(data, index):
    NEWS_DIR.mkdir(parents=True, exist_ok=True)
    by_date = {}
    for item in data.get("items", []):
        by_date.setdefault(item.get("date") or "sconosciuta", []).append(item)
    # Remove stale daily files no longer represented in the snapshot.
    for old in NEWS_DIR.glob("????-??-??.md"):
        if old.stem not in by_date:
            old.unlink()
    days = sorted(by_date, reverse=True)
    categories = Counter = {}
    sources = {}
    cve_items = {}
    item_rows = []
    for date in days:
        rows = sorted(by_date[date], key=lambda it: (-(it.get("added") or 0), it.get("title", "")))
        lines = [f"# 0DayNews · {date}", "", f"Notizie archiviate: {len(rows)}", ""]
        for it in rows:
            title = it.get("title") or "Senza titolo"
            status = "Scartata" if it.get("scartata") else "Selezionata"
            cat = it.get("cat") or "altro"
            cats = list(dict.fromkeys([cat, *(it.get("cats") or [])]))
            src = it.get("source") or "sconosciuta"
            for category in cats:
                categories.setdefault(category, []).append((date, title, it.get("id")))
            sources.setdefault(src, []).append((date, title, it.get("id")))
            for code in it.get("cve") or []:
                cve_items.setdefault(code, []).append((date, title, it.get("id")))
            lines.append(f"## {md_escape(title)}")
            lines.append("")
            lines.append(f"- **Data:** {date} · `{it.get('id','')}`")
            lines.append(f"- **Stato:** {status}")
            lines.append(f"- **Fonte:** {md_escape(src)} · **Categorie:** {md_escape(', '.join(cats))}")
            if it.get("url"):
                lines.append(f"- **Articolo:** {md_link('Apri fonte', it['url'])}")
            if it.get("cve"):
                lines.append("- **CVE:** " + ", ".join(f"`{c}`" for c in it["cve"]))
            if it.get("severity"):
                cvss = f" · CVSS {it['cvss']}" if it.get("cvss") is not None else ""
                lines.append(f"- **Severità:** {it['severity']}{cvss}")
            summary = it.get("why_en") or it.get("why")
            if summary:
                lines.append(f"- **Sintesi:** {md_escape(summary)}")
            for fix in it.get("fixes") or []:
                if fix.get("url"):
                    lines.append(f"- **{md_escape(fix.get('kind') or 'fix')}:** {md_link(fix.get('label') or fix['url'], fix['url'])}")
            for ref in it.get("refs") or []:
                if ref.get("url"):
                    lines.append(f"- **Riferimento:** {md_link(ref.get('label') or ref['url'], ref['url'])}")
            pocs = it.get("pocs") or []
            if pocs:
                lines.append("- **PoC pubbliche:**")
                for poc in pocs:
                    name = poc.get("repo") or poc.get("name") or poc.get("url") or "PoC"
                    remote = poc.get("url") or poc.get("remote_url")
                    local = poc.get("local")
                    captured = poc.get("captured_time") or poc.get("captured_at")
                    local_only = poc.get("remote_alive") is False or not remote
                    poc_codes = list(dict.fromkeys([*(poc.get("cves") or []), *( [poc.get("cve")] if poc.get("cve") else [] )]))
                    code_note = f" — {', '.join('`'+c+'`' for c in poc_codes)}" if poc_codes else ""
                    origin = poc.get("origin") or "PoC-in-GitHub"
                    if local_only and local:
                        url = local_md_path(local)
                        note = f"locale, preso il {captured}" if captured else "locale"
                        lines.append(f"  - {md_link(name, url)} — {note} · {origin}{code_note}")
                    else:
                        line = f"  - {md_link(name, remote)}"
                        if local:
                            line += f" · {md_link('download copia locale' + (f' (presa il {captured})' if captured else ''), local_md_path(local))}"
                        line += code_note + f" · {origin}"
                        lines.append(line)
            lines.append("")
            item_rows.append((date, status, cat, src, title, it.get("id")))
        (NEWS_DIR / f"{date}.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    total = len(data.get("items", []))
    selected = sum(1 for it in data.get("items", []) if not it.get("scartata"))
    discarded = total - selected
    poc_items = sum(1 for it in data.get("items", []) if it.get("pocs"))
    poc_links = sum(len(it.get("pocs") or []) for it in data.get("items", []))
    indexed = [
        "# 0DayNews · Archivio notizie indicizzato", "",
        f"- Snapshot: {data.get('generatedAt', '')}",
        f"- Notizie: {total} · selezionate: {selected} · scartate: {discarded}",
        f"- Notizie con PoC: {poc_items} · link PoC archiviati: {poc_links}",
        f"- PoC locali: {sum(1 for v in index.values() if v.get('local') and (ROOT / v['local']).exists())}",
        "",
        "## Giorni", "",
    ]
    for date in days:
        indexed.append(f"- [{date}]({date}.md) — {len(by_date[date])} notizie")
    indexed += ["", "## Categorie", ""]
    for cat in sorted(categories):
        indexed.append(f"- **{cat}** — {len(categories[cat])} notizie")
    indexed += ["", "## Fonti", ""]
    for src in sorted(sources):
        indexed.append(f"- **{md_escape(src)}** — {len(sources[src])} notizie")
    indexed += ["", "## CVE", ""]
    for code in sorted(cve_items):
        indexed.append(f"- **{code}** — {len(cve_items[code])} notizie")
    indexed += ["", "## Indice notizie", "", "| Data | Stato | Categoria | Fonte | Titolo |", "| --- | --- | --- | --- | --- |"]
    for date, status, cat, src, title, id_ in sorted(item_rows, key=lambda r: (r[0], r[4]), reverse=True):
        indexed.append(f"| [{date}]({date}.md) | {status} | {md_escape(cat)} | {md_escape(src)} | {md_escape(title)} |")
    (NEWS_DIR / "index.md").write_text("\n".join(indexed) + "\n", encoding="utf-8")


def main():
    prefix, data = read_data()
    index = load_index()
    # Collect every remote URL referenced by the snapshot.
    items = data.get("items", [])
    remote_to_cves = {}
    referenced = {}
    for item in items:
        cves = [c for c in (item.get("cve") or []) if isinstance(c, str)]
        for poc in item.get("pocs") or []:
            remote = poc.get("remote_url") or poc.get("url")
            if not poc_url_valid(remote):
                continue
            referenced[remote] = True
            bucket = remote_to_cves.setdefault(remote, {})
            # Each PoC row carries its own CVE; never attach every CVE of a
            # multi-CVE article to every repository in that article.
            poc_cves = [c for c in (poc.get("cves") or []) if isinstance(c, str) and re.fullmatch(r"CVE-\d{4}-\d{4,}", c)]
            poc_cve = poc.get("cve")
            if isinstance(poc_cve, str) and re.fullmatch(r"CVE-\d{4}-\d{4,}", poc_cve):
                if poc_cve not in poc_cves:
                    poc_cves.insert(0, poc_cve)
            for c in poc_cves:
                bucket[c] = 1
            if not poc_cves and len(cves) == 1:
                bucket[cves[0]] = 1
            # Add previously captured archive data for URLs not yet in index.
            if remote not in index:
                index[remote] = {"url": remote}
            origin = poc.get("origin") or ("PoC-in-GitHub" if github_parts(remote) else "PoC")
            old_origin = index[remote].get("origin")
            if not old_origin or ORIGIN_RANK.get(origin, 99) < ORIGIN_RANK.get(old_origin, 99):
                index[remote]["origin"] = origin
            if poc.get("title") and not index[remote].get("title"):
                index[remote]["title"] = poc["title"]
    # Preserve CVEs previously attached to archive entries.
    for remote, cves in remote_to_cves.items():
        entry = index.setdefault(remote, {"url": remote})
        # Replace the mapping with the current per-PoC CVEs so stale labels
        # from older multi-CVE snapshots never survive a refresh.
        entry["cves"] = sorted(cves)
        owner_repo = github_parts(remote)
        gl_path = gitlab_path(remote)
        eid = exploitdb_id(remote)
        if owner_repo:
            entry["repo"] = "/".join(owner_repo)
        elif gl_path:
            entry["repo"] = gl_path
        elif eid:
            entry["repo"] = f"EDB-{eid}"
        else:
            entry["repo"] = entry.get("repo") or (entry.get("title") or remote)[:120]
        default_local = default_local_rel(remote)
        if entry.get("local") and not (ROOT / entry["local"]).exists():
            entry.pop("local", None)
        if not entry.get("local"):
            entry["local"] = default_local
    # Check and archive referenced URLs. Existing files are reused; new or missing ones are fetched.
    urls = sorted(referenced)
    def work(url):
        entry = index[url]
        zip_local = default_local_rel(url)
        md_local = zip_local[:-4] + ".md" if zip_local.endswith(".zip") else zip_local
        zip_path = ROOT / zip_local
        md_path = ROOT / md_local
        is_repo = bool(github_parts(url) or gitlab_path(url))
        is_edb = bool(exploitdb_id(url))
        # Existing oversized ZIPs are replaced by a lightweight README snapshot.
        if zip_path.exists() and zip_path.stat().st_size > MAX_ZIP_BYTES:
            zip_path.unlink(missing_ok=True)
        existing = zip_path if zip_path.exists() else (md_path if md_path.exists() else None)
        alive = remote_alive(url)
        note = ""
        if is_repo:
            if alive and existing is None:
                ok, err = download_zip(url, zip_local)
                if ok:
                    existing = zip_path
                    entry["local"] = zip_local
                    entry["snapshot_kind"] = "zip"
                    entry["captured_at"] = TODAY
                    entry["captured_time"] = CAPTURE_TS
                    note = "downloaded"
                else:
                    label = "/".join(github_parts(url) or ()) or (gitlab_path(url) or "")
                    download_readme(url, md_local, label)
                    existing = md_path
                    entry["local"] = md_local
                    entry["snapshot_kind"] = "readme"
                    entry["captured_at"] = TODAY
                    entry["captured_time"] = CAPTURE_TS
                    note = f"readme fallback ({err})"
        elif is_edb:
            if alive and existing is None:
                ok, err = download_exploitdb(url, md_local)
                if ok:
                    existing = md_path
                    entry["local"] = md_local
                    entry["snapshot_kind"] = "exploit"
                    entry["captured_at"] = TODAY
                    entry["captured_time"] = CAPTURE_TS
                    note = "exploit-db snapshot"
                else:
                    entry.pop("local", None)
                    note = f"exploit-db fallback ({err})"
        else:
            if alive and existing is None:
                download_web_snapshot(url, md_local, entry.get("title") or entry.get("repo") or "")
                existing = md_path
                entry["local"] = md_local
                entry["snapshot_kind"] = "web"
                entry["captured_at"] = TODAY
                entry["captured_time"] = CAPTURE_TS
                note = "web snapshot"
        if existing is not None:
            entry["local"] = zip_local if existing == zip_path else md_local
            if entry.get("snapshot_kind") not in ("zip", "readme", "exploit", "web"):
                entry["snapshot_kind"] = "zip" if existing == zip_path else "readme"
            if not entry.get("captured_at"):
                entry["captured_at"] = datetime.datetime.fromtimestamp(existing.stat().st_mtime, datetime.timezone.utc).date().isoformat()
            entry["captured_time"] = capture_timestamp(existing, entry.get("captured_time") or entry.get("captured_at"))
            entry["size"] = existing.stat().st_size
        else:
            entry.pop("local", None)
            entry.pop("snapshot_kind", None)
        entry["remote_alive"] = alive
        entry["last_checked"] = TODAY
        return url, entry, note
    start = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as executor:
        for i, (url, entry, note) in enumerate(executor.map(work, urls), 1):
            index[url] = entry
            if note:
                print(f"[{i}/{len(urls)}] {url} {note}", file=sys.stderr)
            if i % 100 == 0:
                print(f"Archivio PoC: {i}/{len(urls)} ({time.time()-start:.1f}s)", file=sys.stderr)
    save_index(index)
    # Upload archived copies to independent R2 storage when configured.
    try:
        from r2_storage import R2Client, load_config
        r2 = R2Client(load_config())
    except Exception:
        r2 = None
    if r2 and r2.configured:
        upload_entries = [(url, entry) for url, entry in index.items()
                          if entry.get("local") and (ROOT / entry["local"]).exists()]

        def upload_one(pair):
            url, entry = pair
            local = entry["local"]
            path = ROOT / local
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            uid = entry.get("archive_uid") or secrets.token_hex(16)
            ext = ".md" if local.endswith(".md") else ".zip"
            key = f"p/{uid}{ext}"
            public = r2.public_url(key)
            if (entry.get("archive_uid") == uid and entry.get("archive_key") == key and
                    entry.get("archive_sha256") == digest):
                if entry.get("archive_url") != public:
                    entry["archive_url"] = public
                    return "upload", url, entry
                return "skip", url, entry
            ctype = "application/zip" if ext == ".zip" else "text/markdown; charset=utf-8"
            saved = None
            last_error = None
            for attempt in range(3):
                try:
                    saved = r2.put_file(key, str(path), content_type=ctype)
                    break
                except Exception as exc:
                    last_error = exc
                    time.sleep(1.5 * (attempt + 1))
            if saved is None:
                print(f"  ! R2 upload {key}: {str(last_error)[:180]}", file=sys.stderr)
                return "fail", url, entry
            old_key = entry.get("archive_key")
            if not old_key and entry.get("archive_url") and r2.public_base and entry["archive_url"].startswith(r2.public_base + "/"):
                old_key = entry["archive_url"][len(r2.public_base) + 1:]
            entry["archive_uid"] = uid
            entry["archive_key"] = key
            entry["archive_url"] = public
            entry["archive_sha256"] = saved
            entry["archive_size"] = len(data)
            entry["archive_uploaded_at"] = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
            if old_key and old_key != key:
                try:
                    r2.delete_object(old_key)
                except Exception as exc:
                    print(f"  ! R2 delete {old_key}: {str(exc)[:160]}", file=sys.stderr)
            return "upload", url, entry

        counts = {"upload": 0, "skip": 0, "fail": 0}
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            for i, (status, url, entry) in enumerate(ex.map(upload_one, upload_entries), 1):
                index[url] = entry
                counts[status] += 1
                if i % 100 == 0:
                    print(f"R2 archivio: {i}/{len(upload_entries)} {counts}", file=sys.stderr)
        save_index(index)
        print(f"R2 archivio: {counts['upload']} caricati, {counts['skip']} invariati, {counts['fail']} errori")
    # Apply archive metadata to data.js.
    for item in items:
        pocs = []
        for poc in item.get("pocs") or []:
            remote = poc.get("remote_url") or poc.get("url")
            entry = index.get(remote) if remote else None
            if not entry:
                if not poc.get("local"):
                    continue
                entry = {}
            local = entry.get("local") if entry.get("local") and (ROOT / entry["local"]).exists() else ""
            alive = entry.get("remote_alive", True)
            if not alive and not local:
                continue
            p = dict(poc)
            if remote:
                p["url"] = remote
                p["remote_url"] = remote
            origin = entry.get("origin") or p.get("origin") or ("PoC-in-GitHub" if github_parts(remote) else "PoC")
            p["origin"] = origin
            if entry.get("title") and not p.get("title"):
                p["title"] = entry["title"]
            p["remote_alive"] = bool(alive)
            if local:
                p["local"] = local
                p["captured_at"] = entry.get("captured_at") or ""
                p["captured_time"] = entry.get("captured_time") or ""
            else:
                p.pop("local", None)
                p.pop("captured_at", None)
                p.pop("captured_time", None)
            if entry.get("archive_url"):
                p["archive_url"] = entry.get("archive_url")
                p["archive_uid"] = entry.get("archive_uid", "")
                p["archive_key"] = entry.get("archive_key", "")
                p["archive_sha256"] = entry.get("archive_sha256", "")
                p["archive_uploaded_at"] = entry.get("archive_uploaded_at", "")
            else:
                p.pop("archive_url", None)
                p.pop("archive_uid", None)
                p.pop("archive_key", None)
                p.pop("archive_sha256", None)
                p.pop("archive_uploaded_at", None)
            pocs.append(p)
        item["pocs"] = pocs
        if pocs:
            first = pocs[0]
            poc = dict(item.get("poc") or {})
            poc.update({
                "available": True,
                "url": first.get("url") or first.get("remote_url") or "",
                "repo": first.get("repo") or first.get("name") or "",
                "stars": first.get("stars", 0),
                "count": len(pocs),
                "cve": first.get("cve") or (item.get("cve") or [None])[0],
                "origin": first.get("origin") or "PoC-in-GitHub",
                "remote_alive": first.get("remote_alive", True),
            })
            if first.get("local"):
                poc["local"] = first["local"]
                poc["captured_at"] = first.get("captured_at", "")
                poc["captured_time"] = first.get("captured_time", "")
            if first.get("archive_url"):
                poc["archive_url"] = first["archive_url"]
                poc["archive_uid"] = first.get("archive_uid", "")
                poc["archive_key"] = first.get("archive_key", "")
                poc["archive_sha256"] = first.get("archive_sha256", "")
                poc["archive_uploaded_at"] = first.get("archive_uploaded_at", "")
            item["poc"] = poc
        elif item.get("poc", {}).get("available"):
            item["poc"] = {"available": False}
    write_data(prefix, data)
    render_markdown(data, index)
    local_count = sum(1 for v in index.values() if v.get("local") and (ROOT / v["local"]).exists())
    dead_local = sum(1 for v in index.values() if v.get("remote_alive") is False and v.get("local") and (ROOT / v["local"]).exists())
    recorded = sum(len(item.get("pocs") or []) for item in items)
    print(f"PoC archiviate localmente: {local_count} repository · link registrati: {recorded} · fallback locale per link rimossi: {dead_local}")
    print(f"Markdown: {len([d for d in set(item.get('date') for item in items) if d])} giorni in archive/news/ · indice archive/news/index.md")


if __name__ == "__main__":
    main()
