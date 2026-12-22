#!/usr/bin/env python3
"""Raccoglie notizie di sicurezza da feed pubblici e genera data.js.

Uso:
    python3 scripts/build_data.py                    # scarica i feed e rigenera data.js
    python3 scripts/build_data.py --cache /tmp       # usa i feed già scaricati in /tmp/feed_*.xml
"""
from __future__ import annotations
import argparse, datetime, email.utils, glob, gzip, hashlib, html, json, os, re, sys, threading, time
import http.client, ipaddress, socket, urllib.error, urllib.request, urllib.parse
from collections import Counter
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    from editorial_ai import refresh_and_apply as refresh_editorial_policy
except ImportError:
    if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from editorial_ai import refresh_and_apply as refresh_editorial_policy
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
NOW = datetime.datetime.now(datetime.timezone.utc)
MESI_BREVE = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"]

FEEDS = {
    "thn": ("https://feeds.feedburner.com/TheHackersNews", "The Hacker News", "THN", "media", "thehackernews.com"),
    "theregister": ("https://www.theregister.com/security/headlines.atom", "The Register", "TR", "media", "theregister.com"),
    "darkreading": ("https://www.darkreading.com/rss.xml", "Dark Reading", "DR", "media", "darkreading.com"),
    "bleeping_gnews": ("https://news.google.com/rss/search?q=site:bleepingcomputer.com&hl=en-US&gl=US&ceid=US:en", "BleepingComputer", "BC", "media", "bleepingcomputer.com"),
    "securityweek_gnews": ("https://news.google.com/rss/search?q=site:securityweek.com&hl=en-US&gl=US&ceid=US:en", "SecurityWeek", "SW", "media", "securityweek.com"),
    "helpnet": ("https://www.helpnetsecurity.com/feed/", "Help Net Security", "HNS", "media", "helpnetsecurity.com"),
    "cyberscoop": ("https://cyberscoop.com/feed/", "CyberScoop", "CS", "media", "cyberscoop.com"),
    "record": ("https://therecord.media/feed", "The Record", "TRD", "media", "therecord.media"),
    "krebsonsecurity": ("https://krebsonsecurity.com/feed/", "KrebsOnSecurity", "KREBS", "analisi", "krebsonsecurity.com"),
    "cybersecurity360": ("https://www.cybersecurity360.it/feed/", "Cybersecurity360", "C360", "analisi", "cybersecurity360.it"),
    "certagid": ("https://cert-agid.gov.it/feed/", "CERT-AGID", "AGID", "advisory", "cert-agid.gov.it"),
    "cisa": ("https://www.cisa.gov/cybersecurity-advisories/all.xml", "CISA", "CISA", "advisory", "cisa.gov"),
    "portswiggerresearch": ("https://portswigger.net/research/rss", "PortSwigger Research", "PWR", "ricerca", "portswigger.net"),
    "exploitdb": ("https://www.exploit-db.com/rss.xml", "Exploit-DB", "EDB", "strumenti", "exploit-db.com"),
    "fulldisclosure": ("https://seclists.org/rss/fulldisclosure.rss", "Full Disclosure", "FD", "ricerca", "seclists.org"),
    "osssec": ("https://seclists.org/rss/oss-sec.rss", "oss-sec", "OSS", "ricerca", "seclists.org"),
    "watchtowr": ("https://labs.watchtowr.com/rss/", "watchTowr Labs", "WT", "ricerca", "labs.watchtowr.com"),
    "projectdiscovery": ("https://blog.projectdiscovery.io/rss/", "ProjectDiscovery", "PD", "strumenti", "projectdiscovery.io"),
    "offsec": ("https://www.offsec.com/feed/", "OffSec", "OFF", "ricerca", "offsec.com"),
    "hackthebox": ("https://www.hackthebox.com/blog/rss.xml", "Hack The Box", "HTB", "ricerca", "hackthebox.com"),
    "metasploit": ("https://github.com/rapid7/metasploit-framework/releases.atom", "Metasploit", "MSF", "strumenti", "github.com"),
    "projectzero": ("https://googleprojectzero.blogspot.com/feeds/posts/default", "Google Project Zero", "P0", "ricerca", "projectzero.google"),
    "trailofbits": ("https://blog.trailofbits.com/feed/", "Trail of Bits", "TOB", "ricerca", "blog.trailofbits.com"),
    "unit42": ("https://unit42.paloaltonetworks.com/feed/", "Unit 42", "U42", "threatintel", "unit42.paloaltonetworks.com"),
    "sentinellabs": ("https://www.sentinelone.com/labs/feed/", "SentinelLabs", "SL", "threatintel", "sentinelone.com"),
    "thedfirreport": ("https://thedfirreport.com/feed/", "The DFIR Report", "DFIR", "threatintel", "thedfirreport.com"),
    "sansisc": ("https://isc.sans.edu/rssfeed_full.xml", "SANS ISC", "ISC", "analisi", "isc.sans.edu"),
    "githubsecurity": ("https://github.blog/tag/security/feed/", "GitHub Security", "GH", "strumenti", "github.blog"),
    "cloudflareblog": ("https://blog.cloudflare.com/rss/", "Cloudflare Blog", "CF", "analisi", "blog.cloudflare.com"),
    "hackernews": ("https://hnrss.org/frontpage?points=100", "Hacker News", "HN", "media", "news.ycombinator.com"),
    "securityaffairs": ("https://securityaffairs.com/feed", "Security Affairs", "SA", "media", "securityaffairs.com"),
    "hackread": ("https://hackread.com/feed/", "Hackread", "HR", "media", "hackread.com"),
    "wired": ("https://www.wired.com/feed/category/security/latest/rss", "Wired Security", "WIRED", "media", "wired.com"),
    "infosecuritymag": ("https://www.infosecurity-magazine.com/rss/news/", "Infosecurity Magazine", "IFM", "media", "infosecurity-magazine.com"),
    "thecyberexpress": ("https://thecyberexpress.com/feed/", "The Cyber Express", "TCE", "media", "thecyberexpress.com"),
    "welivesecurity": ("https://www.welivesecurity.com/en/rss/feed/", "ESET WeLiveSecurity", "WLS", "analisi", "welivesecurity.com"),
    "securelist": ("https://securelist.com/feed/", "Securelist", "KL", "threatintel", "securelist.com"),
    "malwarebytes": ("https://www.malwarebytes.com/blog/feed/index.xml", "Malwarebytes Labs", "MB", "analisi", "malwarebytes.com"),
    "agendadigitale": ("https://www.agendadigitale.eu/sicurezza/feed/", "Agenda Digitale Sicurezza", "AD", "analisi", "agendadigitale.eu"),
    "talos": ("https://blog.talosintelligence.com/rss/", "Cisco Talos", "TALOS", "threatintel", "blog.talosintelligence.com"),
    "google_online_security": ("https://security.googleblog.com/feeds/posts/default", "Google Online Security", "GSB", "ricerca", "security.googleblog.com"),
    "microsoft_security": ("https://www.microsoft.com/en-us/security/blog/feed/", "Microsoft Security", "MSRC", "ricerca", "microsoft.com"),
    "cisanews": ("https://www.cisa.gov/news.xml", "CISA News", "CISA", "advisory", "cisa.gov"),
    "rapid7": ("https://www.rapid7.com/blog/rss/", "Rapid7", "R7", "analisi", "rapid7.com"),
    "helpnet_mobile": ("https://www.helpnetsecurity.com/tag/mobile-security/feed/", "Help Net Security Mobile", "HNM", "media", "helpnetsecurity.com"),
    "bleeping_mobile": ("https://news.google.com/rss/search?q=site:bleepingcomputer.com+(android+OR+ios+OR+iphone+OR+mobile+security)&hl=en-US&gl=US&ceid=US:en", "BleepingComputer Mobile", "BCM", "media", "bleepingcomputer.com"),
    "nuclei": ("https://github.com/projectdiscovery/nuclei/releases.atom", "ProjectDiscovery Nuclei", "NUC", "strumenti", "github.com"),
    "ret2": ("https://blog.ret2.io/feed.xml", "ret2 Systems", "RET2", "ricerca", "ret2.io"),
    "snyk": ("https://snyk.io/blog/feed/", "Snyk", "SNYK", "ricerca", "snyk.io"),
    "wiz": ("https://www.wiz.io/feed/rss.xml", "Wiz", "WIZ", "ricerca", "wiz.io"),
    "crowdstrike": ("https://www.crowdstrike.com/en-us/blog/feed/", "CrowdStrike", "CRWD", "threatintel", "crowdstrike.com"),
    "tenable": ("https://www.tenable.com/blog/feed", "Tenable", "TEN", "ricerca", "tenable.com"),
    "qualys": ("https://blog.qualys.com/feed", "Qualys", "QLYS", "ricerca", "qualys.com"),
    "checkpoint": ("https://research.checkpoint.com/feed/", "Check Point Research", "CPR", "threatintel", "research.checkpoint.com"),
    "jfrog": ("https://jfrog.com/blog/feed/", "JFrog", "JF", "analisi", "jfrog.com"),
    "sonatype": ("https://blog.sonatype.com/rss.xml", "Sonatype", "SNT", "ricerca", "sonatype.com"),
    "aqua": ("https://blog.aquasec.com/rss.xml", "Aqua Security", "AQUA", "ricerca", "aquasec.com"),
    "sysdig": ("https://sysdig.com/blog/feed/", "Sysdig", "SYSD", "threatintel", "sysdig.com"),
    "intruder": ("https://www.intruder.io/research/rss.xml", "Intruder", "INT", "ricerca", "intruder.io"),
    "citizenlab": ("https://citizenlab.ca/feed/", "Citizen Lab", "CIT", "ricerca", "citizenlab.ca"),
    "amnesty": ("https://securitylab.amnesty.org/feed/", "Amnesty Security Lab", "ASL", "ricerca", "securitylab.amnesty.org"),
    "metasploit_blog": ("https://www.rapid7.com/blog/tag/metasploit/rss/", "Metasploit Blog", "MSFB", "strumenti", "rapid7.com"),
}
KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
KEV_MIRROR_URL = "https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json"
KEV_DAYS = 30

def recent_kev(raw, today):
    records = json.loads(raw)["vulnerabilities"]
    if not isinstance(records, list) or not records:
        raise ValueError("Invalid or empty CISA KEV catalog")
    start = today - datetime.timedelta(days=KEV_DAYS)
    rows = {}
    for entry in records:
        cve = entry["cveID"]
        date_added = datetime.date.fromisoformat(entry["dateAdded"])
        if start <= date_added <= today and re.fullmatch(r"CVE-\d{4}-\d{4,}", cve):
            if cve not in rows or entry["dateAdded"] > rows[cve]["dateAdded"]:
                rows[cve] = entry
    return sorted(rows.values(), key=lambda entry: (entry["dateAdded"], entry["cveID"]), reverse=True)

def load_recent_kev(cache_dir, today):
    if cache_dir:
        cached_path = os.path.join(cache_dir, "feed_kev.xml")
        if os.path.exists(cached_path):
            with open(cached_path, "rb") as cached:
                return recent_kev(cached.read(), today)
    for url in (KEV_URL, KEV_MIRROR_URL):
        try:
            return recent_kev(fetch(url, timeout=30), today)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"  ! KEV {url}: {exc}", file=sys.stderr)
    print("  ! KEV non aggiornato: mantengo le schede disponibili nello snapshot precedente.", file=sys.stderr)
    return []

CATS = [
    ("vulnerabilita", "Vulnerabilità", "i-vuln"),
    ("malware", "Malware & Ransomware", "i-malware"),
    ("webapp", "Web App", "i-webapp"),
    ("redteam", "Red Team", "i-redteam"),
    ("breach", "Data breach", "i-breach"),
    ("difesa", "Difesa", "i-difesa"),
    ("mobile", "Mobile", "i-mobile"),
    ("cloud", "Cloud & Infra", "i-cloud"),
    ("ai", "AI & LLM", "i-ai"),
    ("network", "Network", "i-network"),
    ("supply", "Supply Chain", "i-supply"),
    ("crypto", "Crittografia & Quantum", "i-crypto"),
    ("identita", "Identità & Accessi", "i-identita"),
    ("ricerca", "Ricerca", "i-ricerca"),
    ("policy", "Policy & Privacy", "i-policy"),
    ("ot", "OT & ICS", "i-ot"),
    ("altro", "Altro", "i-altro"),
]
GENRES = [
    ("media", "Media", "g-media"),
    ("advisory", "Advisory", "g-advisory"),
    ("ricerca", "Ricerca", "g-ricerca"),
    ("threatintel", "Threat Intel", "g-threat"),
    ("strumenti", "Strumenti", "g-tool"),
    ("analisi", "Analisi", "g-analisi"),
]

# --- Testi scartati o a basso segnale -------------------------------------

# --- Storie (notizie correlate) -------------------------------------------

ARCHIVE_DAYS = 64

# --- Legacy editorial overrides (migrated to config) -------------------------
_LEGACY_FILE = os.path.join(ROOT, "config", "editorial_legacy.json")
with open(_LEGACY_FILE, encoding="utf-8") as _legacy_f:
    LEGACY = json.load(_legacy_f)


def _legacy_rx(name):
    entry = LEGACY["regex"][name]
    return re.compile(entry["pattern"], int(entry.get("flags", 0)))


JUNK_RX = _legacy_rx("JUNK_RX")
SCARTATA_RX = _legacy_rx("SCARTATA_RX")
RELEVANCE_RX = _legacy_rx("RELEVANCE_RX")
FORCED_TITLES = list(LEGACY.get("forced_titles", []))
FORCED_RX = re.compile("|".join(FORCED_TITLES), re.I)
STORY_PRIORITY = list(LEGACY.get("story_priority", []))
STORY_MAX = int(LEGACY.get("story_max", 6))
HEADLINES_IT = {k: v for k, v in LEGACY.get("headlines_it", {}).items()}
CURATED = dict(LEGACY.get("curated", {}))
CURATED_EN = dict(LEGACY.get("curated_en", {}))
NOTES = dict(LEGACY.get("notes", {}))
NOTES_EN = dict(LEGACY.get("notes_en", {}))
VENDOR_RULES = [tuple(x) for x in LEGACY.get("vendor_rules", [])]
VENDOR_RX = [(vid, name, color, mono, re.compile(rx, re.I)) for vid, name, color, mono, rx in VENDOR_RULES]
_LIST_LEADS = {k: tuple(v) for k, v in LEGACY.get("list_leads", {}).items()}
_SOURCES_FILE = os.path.join(ROOT, "config", "sources.json")
with open(_SOURCES_FILE, encoding="utf-8") as _sources_f:
    SOURCE_CONFIG = json.load(_sources_f).get("sources", {})
_OVERRIDES_FILE = os.path.join(ROOT, "config", "editorial_overrides.json")
with open(_OVERRIDES_FILE, encoding="utf-8") as _overrides_f:
    EDITORIAL_OVERRIDES = json.load(_overrides_f)


# Titoli brevi per la lettura in italiano. Il titolo della fonte resta in title.




# --- Traduzioni inglesi dei contenuti curati --------------------------------



BADGE = {
    "thn": "THN", "theregister": "TR", "darkreading": "DR", "bleeping_gnews": "BC",
    "securityweek_gnews": "SW", "helpnet": "HNS", "cyberscoop": "CS", "record": "TRD",
    "krebsonsecurity": "K", "cybersecurity360": "C360", "certagid": "AGID", "cisa": "CISA",
    "portswiggerresearch": "PWR", "projectzero": "P0", "trailofbits": "TOB", "unit42": "U42",
    "sentinellabs": "SL", "thedfirreport": "DFIR", "sansisc": "ISC", "githubsecurity": "GH",
    "cloudflareblog": "CF", "hackernews": "HN", "kev": "KEV",
    "securityaffairs": "SA", "hackread": "HR", "wired": "WIRED", "infosecuritymag": "IFM",
    "thecyberexpress": "TCE", "welivesecurity": "WLS", "securelist": "KL", "malwarebytes": "MB",
    "agendadigitale": "AD", "talos": "TALOS", "google_online_security": "GSB",
    "microsoft_security": "MSRC", "cisanews": "CISA", "rapid7": "R7",
    "exploitdb": "EDB", "fulldisclosure": "FD", "osssec": "OSS", "watchtowr": "WT",
    "projectdiscovery": "PD", "offsec": "OFF", "hackthebox": "HTB", "metasploit": "MSF",
    "helpnet_mobile": "HNM", "bleeping_mobile": "BCM", "nuclei": "NUC",
    "ret2": "RET2", "snyk": "SNYK", "wiz": "WIZ", "crowdstrike": "CRWD",
    "tenable": "TEN", "qualys": "QLYS", "checkpoint": "CPR", "jfrog": "JF",
    "sonatype": "SNT", "aqua": "AQUA", "sysdig": "SYSD", "intruder": "INT",
    "citizenlab": "CIT", "amnesty": "ASL", "metasploit_blog": "MSFB",
}


# --- Vendor / prodotto ------------------------------------------------------
# id, nome, colore, monogramma, regex (ordine: dal più specifico al generico)

def detect_vendor(text):
    for vid, name, color, mono, rx in VENDOR_RX:
        if rx.search(text or ""):
            return {"id": vid, "name": name, "color": color, "mono": mono}
    return None

def strip_long_dashes(s):
    if not isinstance(s, str):
        return s
    s = re.sub(r'(?<=\S)[\u2014\u2013](?=\S)', ', ', s)
    s = re.sub(r'\s*[\u2014\u2013]\s*', ' - ', s)
    return s

def strip_dashes_deep(obj, key=None):
    if isinstance(obj, str):
        if key in ("url", "site", "generatedAt", "date", "id", "source", "cat", "genre", "story", "generatedLabel"):
            return obj
        return strip_long_dashes(obj)
    if isinstance(obj, dict):
        return {k: strip_dashes_deep(v, k) for k, v in obj.items()}
    if isinstance(obj, list):
        return [strip_dashes_deep(v, key) for v in obj]
    return obj

# --- Parsing ---------------------------------------------------------------

def txt(el):
    if el is None:
        return ""
    s = html.unescape("".join(el.itertext()))
    return re.sub(r"\s+", " ", s).strip()

def child(el, local):
    for c in el:
        if c.tag.split("}")[-1] == local:
            return c
    return None

def child_text(el, local):
    return txt(child(el, local))

def parse_date(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        dt = email.utils.parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(datetime.timezone.utc)
    except Exception:
        pass
    try:
        dt = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(datetime.timezone.utc)
    except Exception:
        pass
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
        try:
            dt = datetime.datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=datetime.timezone.utc)
            return dt.astimezone(datetime.timezone.utc)
        except Exception:
            pass
    return None

# Feed descriptions from mailing lists often start with the entire mail header.
# Keep the signed public byline. Never reuse the message body as an article lead.
_LIST_HEADER = re.compile(
    r"^Posted by (.{1,100}?) on (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2}\b",
    re.I,
)
_LISTS = {"osssec": "oss-sec", "fulldisclosure": "Full Disclosure"}


def edit_mailing_list_leads(data):
    for item in data["items"]:
        publication = _LISTS.get(item["source"])
        if not publication:
            continue
        lead = item.get("why_en") or item.get("why") or ""
        if not re.match(r"^Posted by\b", lead, re.I):
            continue
        match = _LIST_HEADER.match(lead)
        name = match[1].strip() if match else ""
        if not re.fullmatch(r"[\w .’'(),-]{1,70}", name) or re.search(r"\b(?:at|dot)\b|@|\w\.\w{2,}", name, re.I):
            name = ""
        if name:
            item["byline"] = name
        title = item["title"]
        about = next((p for p in ("Golang", "Node.js", "Apache Pinot", "Apache Druid", "Apache Camel", "Net::SSLeay",
                                   "MediaTek", "Vim", "ProcessWire", "MySQL", "unixODBC", "Apple", "Windows")
                      if re.search(r"\b" + re.escape(p) + r"\b", title, re.I)), "")
        it, en = _LIST_LEADS.get(item["id"], ("", ""))
        if not it:
            if title.lower().startswith("re:"):
                it, en = "La discussione prosegue", "The discussion continues"
            elif re.search(r"\badvisor(?:y|ies)\b|APPLE-SA-", title, re.I):
                it, en = "È stato pubblicato un bollettino di sicurezza", "A security bulletin has been published"
            else:
                it, en = "La lista ha ricevuto una segnalazione di sicurezza", "The list received a security report"
            it += (f" su {about}" if about else "") + "."
            en += (f" about {about}" if about else "") + "."
        item["why"] = it + (f" Segnalazione di {name} su {publication}." if name else f" Lo riferisce {publication}.")
        item["why_en"] = en + (f" Reported by {name} on {publication}." if name else f" Reported on {publication}.")



def clean_summary(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    s = html.unescape(s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"^Article URL:.*?(# Comments: \d+)", "", s).strip()
    return s

def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, application/json, */*", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        data = response.read()
        if data[:2] == b"\x1f\x8b":
            data = gzip.decompress(data)
        return data

def load_feeds(cache_dir=None):
    raw = {}
    def one(name):
        url = FEEDS[name][0]
        if cache_dir:
            safe = re.sub(r"[^a-z0-9]", "", name.lower())
            p = os.path.join(cache_dir, f"feed_{safe}.xml")
            if os.path.exists(p):
                return name, open(p, "rb").read()
        for attempt in range(3):
            try:
                return name, fetch(url)
            except Exception as e:
                if attempt == 2:
                    print(f"  ! {name}: {e}", file=sys.stderr)
                    return name, b""
                time.sleep(1.5 * (attempt + 1))
    with ThreadPoolExecutor(10) as ex:
        for name, data in ex.map(one, FEEDS):
            raw[name] = data
    return raw

def parse_feed(name, data):
    out = []
    if not data:
        return out
    try:
        root = ET.fromstring(data)
    except Exception:
        return out
    for el in root.iter():
        if el.tag.split("}")[-1] not in ("item", "entry"):
            continue
        title = child_text(el, "title")
        if not title:
            continue
        link = child_text(el, "link")
        lk = child(el, "link")
        if lk is not None and lk.attrib.get("href"):
            link = lk.attrib["href"]
        for c in el:
            if c.tag.split("}")[-1] == "link" and c.attrib.get("rel") == "alternate":
                link = c.attrib.get("href", link)
        ds = (child_text(el, "pubDate") or child_text(el, "published") or
              child_text(el, "updated") or child_text(el, "date"))
        dt = parse_date(ds)
        summary = (child_text(el, "description") or child_text(el, "summary") or
                   child_text(el, "content"))
        desc = clean_summary(summary)
        title = clean_summary(title)
        # ripulisce il suffisso dei feed Google News
        title = re.sub(r" - (BleepingComputer|SecurityWeek)$", "", title)
        out.append({
            "source": name, "title": title, "url": link,
            "dt": dt, "desc": desc,
        })
    return out

# --- Classificazione --------------------------------------------------------

def classify(it):
    title = it["title"]
    desc = it.get("desc", "")
    tl = title.lower()
    dl = desc.lower()
    is_ics_advisory = it["source"] == "cisa" and ("/ics-advisory/" in it.get("url", "") or "csaf" in dl or "successful exploitation" in dl)
    if is_ics_advisory:
        return "ot"
    def has(rx, text=tl):
        return bool(re.search(rx, text))
    if has(r"policy|regulation|regulatory|\blaw\b|legal|gdpr|privacy|\bftc\b|antitrust|congress|senate|"
           r"lawmakers|sanction|export control|settlement|fined|fine\b|sued|lawsuit|probe|\bbill\b|"
           r"white house|trump|governors|regulator|\beu\b|european|data protection|\bcourt\b|"
           r"justice, treasury|federal cybersecurity"):
        return "policy"
    if has(r"\bics\b|scada|\bplc\b|industrial|operational technology|substation|water utilit|"
           r"power grid|refrigeration|energy sector|building x|nurse call|simatic|schneider|siemens|"
           r"lantronix|dps telecom|crebri|tenda|tozed|tycon|offis|netis|imaris|lpd-max|"
           r"inductive automation|powerlogic|modicon|pacedrive|scalance|tecnomatix|polarion"):
        return "ot"
    if has(r"android|\bios\b|iphone|ipad|ipados|smartphone|mobile (?:security|malware|app|device|banking|threat|attack)|"
           r"whatsapp|telegram|\bsignal\b|\bapk\b|samsung|galaxy|pixel device|oneplus|xiaomi|harmonyos|"
           r"mobile device|\bmdm\b|\bbyod\b|sim swap|smishing|mobile carrier|ios app|android app"):
        return "mobile"
    if has(r"defen[cs]e|defenders only|blue team|purple team|investigation|titanium|zero-day hunting|\bpqc\b|post-quantum|"
           r"mitigation|playbook|bug bounty|security-audit|open-source security|hardening script|"
           r"secure your repository|gh secure|programmable flow protection|risk of consumer"):
        return "difesa"
    if has(r"bitcoin|taproot|elliptic curve|cryptanalysis|electronic voting|"
           r"cryptographic|kerberos"):
        return "ricerca"
    if has(r"breach|data leak|leaked|exposed|stolen data|data exposure|exposes|customer data|"
           r"database dump|backups? (exposed|stolen)|records|pii|personal data|data theft|"
           r"3rd-party|third-party"):
        return "breach"
    if has(r"ransomware|malware|trojan|botnet|backdoor|wiper|infostealer|stealer|rootkit|"
           r"\brat\b|\bc2\b|command and control|threat actor|extortion|phish|spyware|"
           r"zero-click|worm|destructive|hack-for-hire|espionage|cybercrime|crooks|"
           r"threat group|hacking|hackers? (use|abuse|exploit|target|breach|steal|poison|net|"
           r"automate|now|reportedly|publish|strike)|campaign|\bapt\b|spyware maker|"
           r"attack tools|agentic attack|ai-driven attack|ai-powered attack|attack on|"
           r"targets? |targeting|phishing kit|malicious|supply chain attack|"
           r"crime|arrested|takedown|dismantle|disrupted"):
        return "malware"
    if it["source"] in ("exploitdb", "fulldisclosure", "osssec", "watchtowr",
                        "projectdiscovery", "offsec", "hackthebox", "metasploit") and has(
           r"cve-|vulnerab|flaw|exploit|poc|\brce\b|remote code|code execution|"
           r"ssrf|sql injection|traversal|overflow|bypass|xss|csrf|deserial|"
           r"memory leak|use.after.free|out.of.bounds|privilege|arbitrary|"
           r"authentication|authorization|request forgery|injection"):
        return "vulnerabilita"
    if has(r"oauth|\bsso\b|keycloak|password|passkey|\bmfa\b|2fa|two-factor|identity|"
           r"autofill|credential|account hijack|session hijack|\bsaml\b|\boidc\b|"
           r"email authentication|spoof \d+ brands|spoof over 100 brands"):
        return "identita"
    if has(r"cve-|vulnerab|zero-day|0-day|flaw|\brce\b|remote code|execute code|executes code|privilege escalation|"
           r"authentication bypass|bypass|injection|overflow|xss|csrf|exploit|patch|"
           r"critical bug|advisory|actively exploited|security update|unpatched|"
           r"root across|sandbox escape|bug alarms|bugs|out-of-band|kev|catalog|"
           r"root|vulnerabilities|exposure|resistant|header injection|"
           r"https-first|mischief|dom invader"):
        return "vulnerabilita"
    if has(r"cloud|kubernetes|container|docker|\baws\b|azure|supply chain|\bnpm\b|package|"
           r"extension|open vsx|github|terraform|hashicorp|cluster|serverless|\bcdn\b|"
           r"infrastructure|platform one|data center|\biis\b|apache|exchange|database|redis|"
           r"gitlab|vmware|vcenter|ci/cd|build pipeline|linux|mailbird|ci systems|"
           r"exchange online|build pipeline|ci lockfile|workflows"):
        return "cloud"
    if has(r"research|paper|study|analysis|we found|fuzzer|fuzzing|benchmark|disclosed details|"
           r"researchers|binary formats|algorithm|ios sandbox|macbook|sensors|keystroke|voting|"
           r"pins|pin code|guesses|prediction|detection|protecting|audit"):
        return "ricerca"
    if it["source"] in ("projectzero", "trailofbits", "portswiggerresearch"):
        return "ricerca"
    if has(r"hardening|defense|defence|detection|mitigation|tool|open-source|open source|"
           r"framework|scanner|how to|guide|best practices|playbook|protect|evals|"
           r"bug bounty|security audit|\bsoc\b|zero trust|post-quantum|\bpqc\b|"
           r"encryption|quantum|risk|titanium|security-audit|securing|secure your|"
           r"gh secure|dom invader|programmable flow|hardening|remediation|patch|"
           r"authentication|password|mfa|2fa|credential|lockdown|zero-day"):
        return "difesa"
    if re.search(r"ransomware|malware|spyware|phish|threat actor|attack", dl):
        return "malware"
    if re.search(r"vulnerab|flaw|exploit|patch|cve-", dl):
        return "vulnerabilita"
    fallback = {
        "projectzero": "ricerca", "portswiggerresearch": "ricerca", "trailofbits": "ricerca",
        "unit42": "malware", "sentinellabs": "malware", "thedfirreport": "malware",
        "cisa": "ot", "certagid": "malware", "githubsecurity": "difesa",
        "cloudflareblog": "cloud", "securityweek_gnews": "vulnerabilita",
        "bleeping_gnews": "vulnerabilita", "helpnet": "difesa", "cyberscoop": "policy",
        "record": "breach", "krebsonsecurity": "malware", "cybersecurity360": "difesa",
        "sansisc": "ricerca",
        "securityaffairs": "vulnerabilita", "hackread": "malware", "wired": "policy",
        "infosecuritymag": "vulnerabilita", "thecyberexpress": "breach",
        "welivesecurity": "malware", "securelist": "malware", "malwarebytes": "malware",
        "agendadigitale": "difesa", "talos": "malware", "google_online_security": "ricerca",
        "microsoft_security": "ricerca", "cisanews": "policy", "rapid7": "vulnerabilita",
        "exploitdb": "vulnerabilita", "fulldisclosure": "vulnerabilita", "osssec": "vulnerabilita",
        "watchtowr": "vulnerabilita", "projectdiscovery": "ricerca", "offsec": "ricerca",
        "hackthebox": "ricerca", "metasploit": "ricerca",
        "helpnet_mobile": "mobile", "bleeping_mobile": "mobile", "nuclei": "ricerca",
        "ret2": "ricerca", "snyk": "ricerca", "wiz": "ricerca",
        "crowdstrike": "threatintel", "tenable": "ricerca", "qualys": "ricerca",
        "checkpoint": "ricerca", "jfrog": "analisi", "sonatype": "ricerca",
        "aqua": "ricerca", "sysdig": "ricerca", "intruder": "ricerca",
        "citizenlab": "ricerca", "amnesty": "ricerca", "metasploit_blog": "strumenti",
    }
    return fallback.get(it["source"], "altro")

# Segnali per categorie sovrapponibili. La categoria primaria resta quella
# editoriale storica; le categorie aggiuntive descrivono tecnologie, attori e
# superfici coinvolte nella stessa notizia.
CAT_SIGNALS = {
    "vulnerabilita": r"cve-|vulnerab|zero-day|0-day|flaw|\brce\b|remote code|privilege escalation|authentication bypass|\binjection\b|\boverflow\b|\bxss\b|\bcsrf\b|exploit|\bpatch\b|security update|\badvisory\b|actively exploited|unpatched|out-of-bounds|use.after.free|deserial|arbitrary code|command injection|path traversal|\bssrf\b|bypass",
    "malware": r"ransomware|malware|trojan|botnet|backdoor|wiper|infostealer|stealer|rootkit|\brat\b|spyware|phish|worm|zero-click|extortion|threat actor|\bapt\b|campaign|hacking|hackers|cybercrime|destructive|malicious|loader|dropper",
    "webapp": r"web app|webapp|web application|browser|chrome|firefox|safari|microsoft edge|javascript|typescript|node\.?js|react|next\.?js|nuxt|vue|angular|svelte|wordpress|drupal|joomla|django|flask|rails|laravel|\bphp\b|asp\.?net|\biis\b|exchange|\bowa\b|sharepoint|confluence|jira|citrix|netscaler|fortiweb|\bf5\b|apache|nginx|tomcat|spring|struts|web server|http/2|http2|websocket|cross-site|\bxss\b|\bcsrf\b|sql injection|\bsqli\b|\bssrf\b|graphql|rest api|api endpoint|postman|api security|ckeditor|tinymce|vite|webpack|browser extension|oauth|saml",
    "redteam": r"red team|red-team|offensive|exploit|exploitdb|metasploit|penetration test|pentest|hackthebox|offsec|command and control|\bc2\b|payload|privilege escalation|lateral movement|credential dumping|kerberoast|bloodhound|nuclei|fuzzing|bug bounty|writeup|proof.of.concept|\bpoc\b|attack chain|active exploitation|weaponized|exploit kit|post-exploitation|reverse shell|web shell|amsi|edr bypass|av evasion|initial access|persistence",
    "breach": r"data breach|\bbreach\b|data leak|leaked|exposed|stolen data|data exposure|customer data|database dump|records|\bpii\b|personal data|data theft|unauthorized access|compromise",
    "difesa": r"defen[cs]e|defenders only|blue team|purple team|mitigation|playbook|hardening|detection|monitoring|\bsoc\b|incident response|remediation|security audit|zero trust|post-quantum|secure your|best practices|how to|guide|checklist",
    "mobile": r"android|\bios\b|iphone|ipad|ipados|smartphone|mobile|whatsapp|telegram|\bsignal\b|\bapk\b|samsung|galaxy|pixel|oneplus|xiaomi|harmonyos|\bmdm\b|\bbyod\b|sim swap|smishing|mobile carrier",
    "cloud": r"cloud|kubernetes|container|docker|\baws\b|azure|google cloud|\bgcp\b|terraform|hashicorp|serverless|data center|virtualization|vmware|vcenter|hypervisor|storage bucket|ci/cd|github|gitlab|saas",
    "ai": r"\bllm\b|large language model|chatgpt|openai|claude|gemini|copilot|prompt injection|jailbreak|agentic|machine learning|neural|model context protocol|\bmcp\b|deepfake|generative|hugging face|langchain|ollama|vllm|ai model|ai agent|ai-powered|ai-driven|litellm|\brag\b|vector database|anthropic|mistral|grok|deepseek",
    "network": r"network|router|firewall|\bvpn\b|gateway|cisco|juniper|fortinet|palo alto|check point|sonicwall|netgear|\btp-link\b|d-link|mikrotik|adguard|\bdns\b|\bbgp\b|\btcp\b|\budp\b|ipv4|ipv6|\btls\b|\bssl\b|wi-?fi|\b5g\b|\blte\b|proxy|load balancer|netscaler|citrix|\bf5\b|\bsmb\b|\bssh\b|\brdp\b|port forwarding|perimeter|edge device|zero trust|network access|base station|wireless|bluetooth|rfid|\bnfc\b",
    "supply": r"supply chain|dependenc|package registry|\bnpm\b|pypi|rubygems|cargo|crates\.io|nuget|maven|open.source package|typosquat|dependency confusion|malicious package|third.party component|\bsbom\b|provenance|build pipeline|ci/cd|github action|compromised package|software supply|open vsx|marketplace",
    "crypto": r"cryptograph|cryptanalysis|encryption|decryption|\btls\b|\bssl\b|\bpgp\b|\bgpg\b|certificate|private key|public key|\brsa\b|\becc\b|elliptic|post.quantum|\bpqc\b|quantum|bitcoin|cryptocurrency|blockchain|wallet|taproot|kerberos|\bhash(?:ing|es)?\b|digital signature|zero.knowledge|passkey",
    "identita": r"oauth|\bsso\b|keycloak|password|passkey|\bmfa\b|2fa|two-factor|identity|credential|account hijack|session hijack|\bsaml\b|\boidc\b|authentication|authorization|access token|directory service|active directory",
    "ricerca": r"research|\bpaper\b|\bstudy\b|\banalysis\b|we found|fuzzer|fuzzing|benchmark|researchers|disclosed details|\baudit\b|reverse engineer|teardown|exploit chain|proof of concept|vulnerability research|writeup",
    "policy": r"policy|regulation|regulatory|\blaw\b|legal|gdpr|privacy|\bftc\b|antitrust|congress|senate|lawmakers|sanction|export control|settlement|fined|lawsuit|probe|\bbill\b|white house|regulator|\beu\b|european|data protection|\bcourt\b|treasury|federal cybersecurity|compliance",
    "ot": r"\bics\b|scada|\bplc\b|industrial|operational technology|substation|water utilit|power grid|energy sector|simatic|schneider|siemens|lantronix|modicon|scalance|ot network|building automation",
}
RED_SOURCES = {"exploitdb", "fulldisclosure", "osssec", "watchtowr", "projectdiscovery",
               "offsec", "hackthebox", "metasploit", "metasploit_blog", "ret2", "intruder"}

def classify_categories(it, primary, extra_text=""):
    text = " ".join(filter(None, [it.get("title", ""), it.get("desc", ""), extra_text])).lower()
    cats = [primary]
    ai_signal = bool(re.search(r"\bAI\b", " ".join(filter(None, [it.get("title", ""), it.get("desc", ""), extra_text]))) or
                     re.search(CAT_SIGNALS["ai"], text, re.I))
    for key, rx in CAT_SIGNALS.items():
        if key == "ai":
            matched = ai_signal
        else:
            matched = bool(re.search(rx, text, re.I))
        if matched and key not in cats:
            cats.append(key)
    if it.get("source") in RED_SOURCES and "redteam" not in cats:
        cats.append("redteam")
    order = {c[0]: i for i, c in enumerate(CATS)}
    # La primaria resta in testa; le secondarie seguono l'ordine delle categorie.
    extras = sorted((c for c in cats[1:] if c != primary), key=lambda c: order.get(c, 99))
    return [primary] + extras[:4]

def genre_for(it, cat):
    src_genre = FEEDS[it["source"]][3]
    title = it["title"].lower()
    if it["source"] in ("githubsecurity", "portswiggerresearch", "trailofbits", "cloudflareblog", "projectzero",
                        "exploitdb", "fulldisclosure", "osssec", "watchtowr", "projectdiscovery",
                        "offsec", "hackthebox", "metasploit"):
        if re.search(r"tool|open.sourc|open source|release|scanner|invader|playbook|gh secure|security-audit|framework|extensions?|hardening|skill|exploit|poc|payload|fuzzer", title):
            return "strumenti"
        if it["source"] in ("githubsecurity", "portswiggerresearch", "trailofbits", "projectzero",
                            "fulldisclosure", "osssec", "watchtowr", "offsec", "hackthebox"):
            return "ricerca"
    if src_genre == "media" and cat == "ricerca":
        return "ricerca"
    if it["source"] == "cisa":
        return "advisory"
    return src_genre

def era_scartata(it, cat):
    if it["source"] in ADVISORY_SOURCES:
        return False
    if it.get("genre") == "advisory" or ANNOUNCEMENT_RX.search(it["title"]):
        return False
    if hn_off_topic(it, cat) or SCARTATA_RX.search(it["title"]):
        return True
    # avvisi ICS molto generici o vecchi: utili ma non in prima pagina
    if it["source"] == "cisa" and cat == "ot":
        return False
    if it["source"] == "sansisc" and re.search(r"Stormcast|Podcast", it["title"], re.I):
        return True
    return False


def get_override(pattern, mapping):
    for k, v in mapping.items():
        if re.search(k, pattern, re.I):
            return v
    return None

def fmt_it_date(dt):
    mesi = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"]
    return f"{dt.day} {mesi[dt.month-1]}"

# --- Severity CVE (CVE Services API + fallback euristico) -------------------

SEV_RANK = {"critical": 4, "high": 3, "medium": 2, "low": 1, "unknown": 0}

def severity_from_score(score, label=""):
    label = (label or "").lower()
    if "critical" in label:
        return "critical"
    if "high" in label or "important" in label:
        return "high"
    if "medium" in label or "moderate" in label:
        return "medium"
    if "low" in label:
        return "low"
    try:
        score = float(score)
    except Exception:
        return "unknown"
    if score >= 9.0:
        return "critical"
    if score >= 7.0:
        return "high"
    if score >= 4.0:
        return "medium"
    if score > 0:
        return "low"
    return "unknown"

def extract_cvss(metrics):
    best_score, best_sev = None, ""
    for m in metrics or []:
        if not isinstance(m, dict):
            continue
        for key in ("cvssV4_0", "cvssV3_1", "cvssV3_0", "cvssV2_0"):
            cv = m.get(key)
            if isinstance(cv, dict):
                score = cv.get("baseScore")
                sev = cv.get("baseSeverity") or ""
                if score is not None:
                    try:
                        sf = float(score)
                    except Exception:
                        continue
                    if best_score is None or sf > best_score:
                        best_score, best_sev = sf, sev
        other = m.get("other")
        if isinstance(other, dict):
            c = other.get("content")
            if isinstance(c, dict):
                v = str(c.get("value") or "")
                if v.lower() in ("critical", "high", "important", "medium", "moderate", "low"):
                    if best_sev == "":
                        best_sev = v
    return best_score, (severity_from_score(best_score, best_sev) if best_score is not None or best_sev else "unknown")

# --- Link pubblici: una verifica per destinazione, inclusi i redirect ---------

SITE_LINKS = {
    "enkk": "https://enkk.me/aio/",
    "mz": "https://macchinazero.com/",
    "comment": "https://macchinazero.com/submit?sub=cybersecurity",
}
FIX_LABELS = {"patch": "Patch", "hotfix": "Hotfix", "advisory": "Advisory"}
NVD = "https://nvd.nist.gov/vuln/detail/"

def public_url(url):
    """I feed e le destinazioni dei redirect sono dati esterni."""
    if not isinstance(url, str) or re.search(r"[\s\\\x00-\x1f]", url):
        return False
    try:
        parts = urllib.parse.urlsplit(url)
        if (parts.scheme not in ("https", "http") or not parts.hostname
                or parts.username is not None or parts.port not in (None, 80, 443)):
            return False
        addresses = socket.getaddrinfo(parts.hostname, parts.port or 443, type=socket.SOCK_STREAM)
        return bool(addresses) and all(ipaddress.ip_address(a[4][0]).is_global for a in addresses)
    except (OSError, ValueError, UnicodeError):
        return False

class PublicRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections = 5

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not public_url(newurl):
            raise ValueError("redirect non pubblico")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def valid_status(code):
    return 200 <= code < 400 or code in (401, 403, 405, 429)

def link_status(url):
    if not public_url(url):
        return 0
    opener = urllib.request.build_opener(PublicRedirect)
    # Se HEAD fallisce, riprova con GET senza leggere il corpo della risposta.
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
            with opener.open(req, timeout=7) as response:
                return response.status
        except urllib.error.HTTPError as error:
            code = error.code
            error.close()
            # HEAD può rispondere 404/410/405 su siti che servono il GET:
            # riprova sempre col GET, non solo per errori di trasporto.
            if valid_status(code) or method == "GET":
                return code
        except (OSError, ValueError, http.client.HTTPException):
            if method == "GET":
                return 0
    return 0

def check_links(urls):
    # Alterna i domini per evitare raffiche simultanee sullo stesso servizio.
    hosts = Counter()
    def order(url):
        host = url.partition("://")[2].partition("/")[0].lower()
        hosts[host] += 1
        return hosts[host]

    urls = sorted(sorted(set(urls)), key=order)
    with ThreadPoolExecutor(12) as executor:
        statuses = dict(zip(urls, executor.map(link_status, urls)))
    # Riprova con concorrenza ridotta errori di trasporto e risposte transitorie.
    retry = [u for u, code in statuses.items() if not valid_status(code)]
    if retry:
        with ThreadPoolExecutor(3) as executor:
            statuses.update(zip(retry, executor.map(link_status, retry)))
    bad = [u for u, code in statuses.items() if not valid_status(code)]
    print(f"Link: {len(urls)} URL unici, {len(bad)} esclusi, HTTP {dict(Counter(statuses.values()))}")
    for url in bad:
        print(f"  ! {statuses[url] or 'errore'} {url}", file=sys.stderr)
    return {u for u, code in statuses.items() if valid_status(code)}

def classify_fix(ref):
    url = (ref.get("url") or "").strip()
    tags = {tag.lower() for tag in (ref.get("tags") or [])}
    text = urllib.parse.unquote(url + " " + (ref.get("name") or "")).lower()
    if not url.startswith(("https://", "http://")) or "exploit" in tags or url.startswith(NVD):
        return None
    if "hotfix" in tags or re.search(r"hot[-_ ]?fix|emergency[-_ ]patch|out[-_ ]of[-_ ]band", text):
        kind = "hotfix"
    elif "patch" in tags or re.search(r"/(?:commits?|releases?|patches|security-updates?)/|\.patch\b|\bpatch\b", text):
        kind = "patch"
    elif (tags.intersection({"vendor-advisory", "advisory"}) or
          re.search(r"advis(?:ory|ories)|update-guide|security[-_/ ](?:bulletin|alert|notice|fix|release)|"
                    r"/(?:psirt|bulletins?|security/updates?|support/(?:articles?|kb))/|"
                    r"//(?:support|psirt|security)\.|/kb/|/security\.html", text)):
        kind = "advisory"
    else:
        return None
    return {"label": FIX_LABELS[kind], "url": url, "kind": kind}

def read_snapshot(path):
    with open(path, encoding="utf-8") as f:
        return json.loads(f.read().split("window.OBS_DATA = ", 1)[1].rstrip(";\n"))

def published_urls(data):
    urls = set(data["links"].values())
    urls.update(v["url"] for v in data["cves"].values() if v.get("url"))
    for item in data["items"]:
        urls.add(item["url"])
        urls.update(r["url"] for r in item["refs"] + item["fixes"])
        if item.get("poc", {}).get("available"):
            urls.add(item["poc"]["url"])
        for repo in item.get("pocs", []):
            urls.add(repo["url"])
    return urls

def affected_product(cna):
    """Etichetta sintetica solo se la CVE identifica un prodotto o vendor univoco."""
    affected = [row for row in cna.get("affected") or [] if isinstance(row, dict)]
    for field in ("product", "vendor"):
        names = {str(row.get(field) or "").strip() for row in affected}
        if len(names) == 1:
            name = names.pop()
            if 0 < len(name) <= 64 and name.lower() not in ("n/a", "unknown", "unspecified", "*"):
                return name
    return None

def fetch_cve_severity(cves):
    result = {}
    def one(cve):
        url = "https://cveawg.mitre.org/api/cve/" + urllib.parse.quote(cve)
        try:
            raw = fetch(url, timeout=10)
            d = json.loads(raw)
            cont = d.get("containers") or {}
            metrics = []
            cna = cont.get("cna") or {}
            metrics.extend(cna.get("metrics") or [])
            for adp in cont.get("adp") or []:
                if isinstance(adp, dict):
                    metrics.extend(adp.get("metrics") or [])
            score, sev = extract_cvss(metrics)
            refs = cna.get("references") or []
            fixes = [fix for r in refs if isinstance(r, dict) and (fix := classify_fix(r))]
            info = {"score": round(score, 1) if score is not None else None,
                    "severity": sev, "fixes": fixes}
            product = affected_product(cna)
            if product:
                info["product"] = product
            return cve, info
        except Exception:
            pass
        return cve, None
    if not cves:
        return result
    with ThreadPoolExecutor(8) as ex:
        for cve, info in ex.map(one, cves):
            if info is not None:
                result[cve] = info
    return result

def enrich_severity(items):
    cve_ids = sorted({c for it in items for c in (it.get("cve") or [])})
    fetched = fetch_cve_severity(cve_ids)
    cve_map = {}
    fixes = {}
    for cve in cve_ids:
        info = fetched.get(cve, {"score": None, "severity": "unknown"})
        fixes[cve] = info.pop("fixes", [])
        cve_map[cve] = {**info, "url": NVD + cve}
    for it in items:
        ids = it.get("cve") or []
        # Multiple CVEs can require different products' releases. Preserve
        # the historical shape for one CVE and bind each multi-CVE reference.
        it["fixes"] = [
            {**ref, "cve": cve, "product": cve_map[cve].get("product")} if len(ids) > 1 else ref
            for cve in ids for ref in fixes[cve]
        ]
        if not ids:
            continue
        best = max((cve_map[c] for c in ids), key=lambda x: (SEV_RANK[x["severity"]], x["score"] or 0))
        it["severity"] = best["severity"]
        if best["score"] is not None:
            it["cvss"] = best["score"]
    return cve_map

# --- PoC pubbliche (PoC-in-GitHub) -----------------------------------------

POC_API = "https://poc-in-github.motikan2010.net/api/v1/?cve_id="
NVD_API = "https://services.nvd.nist.gov/rest/json/cves/2.0?cveId="
EXPLOITDB_SEARCH = "https://www.exploit-db.com/search?cve="
GITLAB_SEARCH = "https://gitlab.com/api/v4/projects?search="
GITHUB_SEARCH = "https://api.github.com/search/repositories?q="
EXTRA_SOURCES_FILE = os.path.join(ROOT, "archive", "pocs", "exploit_sources.json")
EXTRA_SOURCES_TTL = 7 * 24 * 3600
EXTRA_SOURCES = ("nvd", "exploitdb", "gitlab", "github_search")
EXTRA_LABELS = {
    "poc-in-github": "PoC-in-GitHub",
    "github_search": "GitHub Search",
    "gitlab": "GitLab",
    "exploitdb": "Exploit-DB",
    "nvd": "NVD",
}
EXTRA_ORIGIN_RANK = {"PoC-in-GitHub": 0, "GitHub Search": 1, "GitLab": 2, "Exploit-DB": 3, "NVD": 4}
_NVD_LOCK = threading.Lock()
_NVD_LAST = [0.0]
_GH_LOCK = threading.Lock()
_GH_LAST = [0.0]
_NO_TOKEN_LOGGED = [False]

def fetch_poc_map(cves):
    """Restituisce {cve: [repo, ...]} interrogando PoC-in-GitHub; tollera i fallimenti."""
    result = {}
    if not cves:
        return result
    def one(cve):
        for attempt in range(2):
            try:
                raw = fetch(POC_API + urllib.parse.quote(cve), timeout=8)
                data = json.loads(raw)
                pocs = data.get("pocs") or []
                cleaned = []
                for p in pocs:
                    url = p.get("html_url") or ""
                    if not url.startswith("https://github.com/"):
                        continue
                    cleaned.append({
                        "url": url,
                        "name": p.get("full_name") or p.get("name") or url.rsplit("/", 1)[-1],
                        "stars": int(p.get("stargazers_count") or 0),
                        "origin": EXTRA_LABELS["poc-in-github"],
                    })
                return cve, cleaned
            except Exception:
                if attempt == 0:
                    time.sleep(1)
        return cve, None
    with ThreadPoolExecutor(10) as ex:
        for cve, pocs in ex.map(one, cves):
            if pocs is not None:
                result[cve] = pocs
    return result

def _http_json(url, headers=None, timeout=15, retries=1):
    req_headers = {
        "User-Agent": UA,
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "gzip",
    }
    req_headers.update(headers or {})
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=req_headers)
            with urllib.request.urlopen(req, timeout=timeout) as response:
                raw = response.read()
                if raw[:2] == b"\x1f\x8b":
                    raw = gzip.decompress(raw)
            return json.loads(raw)
        except Exception:
            if attempt < retries:
                time.sleep(1.2 * (attempt + 1))
    return None

def _poc_repo_name(url, fallback=""):
    try:
        parts = urllib.parse.urlsplit(url)
        host = (parts.hostname or "").lower()
        segs = [p for p in parts.path.split("/") if p]
        if host == "github.com" and len(segs) >= 2:
            return f"{segs[0]}/{segs[1].removesuffix('.git')}"
        if host == "gitlab.com" and segs:
            clean = []
            for seg in segs:
                if seg == "-":
                    break
                clean.append(seg)
            if clean:
                return "/".join(clean)
        if host in ("exploit-db.com", "www.exploit-db.com") and len(segs) >= 2 and segs[0] == "exploits":
            return f"EDB-{segs[1]}"
        if fallback:
            return fallback
        path = parts.path.rstrip("/")
        return (host + path)[:120] or url[:120]
    except Exception:
        return (fallback or url)[:120]

def load_extra_sources():
    try:
        with open(EXTRA_SOURCES_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("cves"), dict):
            return data
    except (OSError, ValueError):
        pass
    return {"version": 1, "updated_at": "", "cves": {}}

def save_extra_sources(cache):
    os.makedirs(os.path.dirname(EXTRA_SOURCES_FILE), exist_ok=True)
    cache["version"] = 1
    cache["updated_at"] = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    tmp = EXTRA_SOURCES_FILE + f".{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    os.replace(tmp, EXTRA_SOURCES_FILE)

def _wait_rate(lock, last, interval):
    with lock:
        wait = last[0] + interval - time.time()
        if wait > 0:
            time.sleep(wait)
        last[0] = time.time()

def fetch_nvd_exploits(cve):
    interval = 0.7 if os.environ.get("NVD_API_KEY") else 6.1
    _wait_rate(_NVD_LOCK, _NVD_LAST, interval)
    headers = {}
    if os.environ.get("NVD_API_KEY"):
        headers["apiKey"] = os.environ["NVD_API_KEY"]
    data = _http_json(NVD_API + urllib.parse.quote(cve), headers=headers, timeout=20, retries=1)
    if not isinstance(data, dict):
        return None
    vulns = data.get("vulnerabilities") or []
    if not vulns:
        return []
    seen = set()
    out = []
    for ref in (vulns[0].get("cve") or {}).get("references") or []:
        if not isinstance(ref, dict):
            continue
        tags = {str(tag).lower() for tag in (ref.get("tags") or [])}
        if "exploit" not in tags:
            continue
        url = str(ref.get("url") or "").strip()
        if not url.startswith("https://") or url in seen:
            continue
        seen.add(url)
        out.append({"url": url, "name": _poc_repo_name(url), "stars": 0, "title": "NVD exploit reference"})
    return out

def fetch_exploitdb(cve):
    body = cve.split("-", 1)[1] if "-" in cve else cve
    headers = {
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://www.exploit-db.com/",
    }
    data = _http_json(EXPLOITDB_SEARCH + urllib.parse.quote(body), headers=headers, timeout=15, retries=1)
    if not isinstance(data, dict):
        return None
    out = []
    seen = set()
    for rec in data.get("data") or []:
        if not isinstance(rec, dict):
            continue
        eid = str(rec.get("id") or "").strip()
        if not re.fullmatch(r"\d+", eid):
            continue
        codes = []
        for code in rec.get("code") or []:
            if isinstance(code, dict):
                codes.append(str(code.get("code") or ""))
        if body not in codes and not any(body in c for c in codes):
            continue
        url = f"https://www.exploit-db.com/exploits/{eid}"
        if url in seen:
            continue
        seen.add(url)
        desc = rec.get("description")
        title = ""
        if isinstance(desc, list) and desc:
            title = str(desc[-1])
        elif isinstance(desc, str):
            title = desc
        out.append({"url": url, "name": f"EDB-{eid}", "stars": 0, "title": title.strip()})
    out.sort(key=lambda row: row["name"], reverse=True)
    return out

def fetch_gitlab_projects(cve):
    url = (GITLAB_SEARCH + urllib.parse.quote(cve) +
           "&per_page=20&order_by=last_activity_at&sort=desc")
    headers = {}
    if (os.environ.get("GITLAB_TOKEN") or "").strip():
        headers["PRIVATE-TOKEN"] = os.environ["GITLAB_TOKEN"].strip()
    data = _http_json(url, headers=headers, timeout=15, retries=1)
    if not isinstance(data, list):
        return None
    limit = int(os.environ.get("EXPLOIT_SOURCE_MAX_PER_CVE", "6"))
    out = []
    seen = set()
    needle = cve.upper()
    for proj in data:
        if not isinstance(proj, dict):
            continue
        web_url = str(proj.get("web_url") or "").strip()
        if not web_url.startswith("https://gitlab.com/") or web_url in seen:
            continue
        text = " ".join(str(proj.get(k) or "") for k in ("name", "path_with_namespace", "description")).upper()
        if needle not in text:
            continue
        seen.add(web_url)
        out.append({
            "url": web_url,
            "name": str(proj.get("path_with_namespace") or _poc_repo_name(web_url)),
            "stars": int(proj.get("star_count") or 0),
            "title": str(proj.get("description") or "").strip()[:200],
        })
    out.sort(key=lambda row: (-row["stars"], row["name"]))
    return out[:limit]

def _github_token():
    for key in ("POC_GITHUB_TOKEN", "GITHUB_TOKEN", "GH_TOKEN"):
        value = (os.environ.get(key) or "").strip()
        if value:
            return value
    return ""

def fetch_github_search(cve, token):
    if not token:
        return None
    _wait_rate(_GH_LOCK, _GH_LAST, 2.1)
    query = urllib.parse.quote(f'"{cve}" in:name,description')
    url = f"{GITHUB_SEARCH}{query}&sort=stars&order=desc&per_page=10"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    data = _http_json(url, headers=headers, timeout=15, retries=1)
    if not isinstance(data, dict):
        return None
    limit = int(os.environ.get("EXPLOIT_SOURCE_MAX_PER_CVE", "6"))
    out = []
    seen = set()
    needle = cve.upper()
    for repo in data.get("items") or []:
        if not isinstance(repo, dict):
            continue
        html_url = str(repo.get("html_url") or "").strip()
        if not html_url.startswith("https://github.com/") or html_url in seen:
            continue
        full_name = str(repo.get("full_name") or _poc_repo_name(html_url))
        text = " ".join([full_name, str(repo.get("name") or ""), str(repo.get("description") or "")]).upper()
        if needle not in text:
            continue
        seen.add(html_url)
        out.append({
            "url": html_url,
            "name": full_name,
            "stars": int(repo.get("stargazers_count") or 0),
            "title": str(repo.get("description") or "").strip()[:200],
        })
    out.sort(key=lambda row: (-row["stars"], row["name"]))
    return out[:limit]

def fetch_extra_poc_map(cves):
    """Cerca exploit anche su NVD, Exploit-DB, GitLab e ricerca repository GitHub."""
    clean_cves = sorted({c for c in cves if isinstance(c, str) and re.fullmatch(r"CVE-\d{4}-\d{4,}", c)})
    if not clean_cves:
        return {}
    cache = load_extra_sources()
    records = cache.setdefault("cves", {})
    now = time.time()
    limit = int(os.environ.get("EXPLOIT_SOURCES_REFRESH_LIMIT", "35"))
    changed = False
    token = _github_token()
    fetchers = {
        "nvd": lambda cve: fetch_nvd_exploits(cve),
        "exploitdb": lambda cve: fetch_exploitdb(cve),
        "gitlab": lambda cve: fetch_gitlab_projects(cve),
        "github_search": lambda cve: fetch_github_search(cve, token),
    }
    if not token and not _NO_TOKEN_LOGGED[0]:
        _NO_TOKEN_LOGGED[0] = True
        print("  ! GitHub search senza token: imposta POC_GITHUB_TOKEN o GITHUB_TOKEN", file=sys.stderr)
    for source in EXTRA_SOURCES:
        pending = []
        for cve in clean_cves:
            rec = records.get(cve) or {}
            state = rec.get(source)
            if not isinstance(state, dict) or not isinstance(state.get("items"), list):
                pending.append((0, cve))
            elif now - float(state.get("fetched_at") or 0) > EXTRA_SOURCES_TTL:
                pending.append((1, cve))
        pending.sort()
        pending = [cve for _, cve in pending[:limit]]
        if not pending:
            continue
        if source == "github_search" and not token:
            continue
        if source == "nvd":
            max_workers = 1
        elif source == "github_search":
            max_workers = 1
        else:
            max_workers = 4
        def one(cve):
            return cve, fetchers[source](cve)
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            for cve, items in ex.map(one, pending):
                if items is None:
                    continue
                rec = records.setdefault(cve, {})
                rec[source] = {
                    "fetched_at": now,
                    "items": items,
                }
                changed = True
    if changed:
        save_extra_sources(cache)
    result = {}
    for cve in clean_cves:
        rec = records.get(cve) or {}
        entries = []
        seen = set()
        for source in EXTRA_SOURCES:
            state = rec.get(source)
            if not isinstance(state, dict):
                continue
            label = EXTRA_LABELS[source]
            for item in state.get("items") or []:
                if not isinstance(item, dict):
                    continue
                url = str(item.get("url") or "").strip().rstrip("/")
                if not url.startswith("https://") or url in seen:
                    continue
                seen.add(url)
                entry = {
                    "url": url,
                    "name": str(item.get("name") or _poc_repo_name(url)),
                    "stars": int(item.get("stars") or 0),
                    "origin": label,
                }
                if item.get("title"):
                    entry["title"] = str(item["title"])
                entries.append(entry)
        if entries:
            result[cve] = entries
    return result

def link_key(url):
    # Lo stesso articolo è talvolta citato con http, https, slash o frammenti diversi.
    parts = urllib.parse.urlsplit(url)
    return parts.netloc.lower(), parts.path.rstrip("/"), parts.query

def hn_item_id(item):
    if item["source"] != "hackernews":
        return None
    parts = urllib.parse.urlsplit(item["url"])
    if parts.hostname != "news.ycombinator.com" or parts.path.rstrip("/") != "/item":
        return None
    ids = urllib.parse.parse_qs(parts.query).get("id", [])
    return ids[0] if len(ids) == 1 and ids[0].isdigit() else None

def hn_off_topic(item, cat):
    return (item["source"] == "hackernews" and cat == "altro"
            and re.match(r"^Tell HN\s*:", item["title"], re.I)
            and not ANNOUNCEMENT_RX.search(item["title"]))

def load_poc_archive():
    try:
        with open(os.path.join(ROOT, "archive/pocs/index.json"), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}

def verify_items(items, cves, skip_poc):
    # Le schede KEV sono avvisi per remediation, non input alla ricerca PoC.
    news_cves = {cve for it in items for cve in it.get("cve", [])}
    repos = {} if skip_poc or not news_cves else fetch_poc_map(sorted(news_cves))
    extra_repos = {}
    if not skip_poc and news_cves:
        try:
            extra_repos = fetch_extra_poc_map(sorted(news_cves))
        except Exception as exc:
            print(f"  ! fonti exploit aggiuntive non aggiornate: {str(exc)[:160]}", file=sys.stderr)
    for cve, entries in extra_repos.items():
        bucket = repos.setdefault(cve, [])
        present = {row.get("url") for row in bucket}
        for row in entries:
            if row.get("url") not in present:
                bucket.append(row)
                present.add(row.get("url"))
    archive = load_poc_archive()
    archived_by_cve = {}
    for aurl, entry in archive.items():
        if not isinstance(entry, dict): continue
        local = entry.get("local")
        if not local or not os.path.exists(os.path.join(ROOT, local)): continue
        for cve in entry.get("cves") or []:
            archived_by_cve.setdefault(cve, []).append({
                "url": aurl,
                "name": entry.get("repo") or aurl.rstrip("/").rsplit("/", 1)[-1],
                "stars": int(entry.get("stars") or 0),
                "origin": entry.get("origin") or "PoC-in-GitHub",
                "local": local,
                "captured_at": entry.get("captured_at") or "",
                "captured_time": entry.get("captured_time") or "",
                "archive_url": entry.get("archive_url") or "",
                "archive_uid": entry.get("archive_uid") or "",
                "archive_key": entry.get("archive_key") or "",
                "archive_sha256": entry.get("archive_sha256") or "",
            })
    urls = set(SITE_LINKS.values())
    urls.update(info["url"] for info in cves.values())
    urls.update(repo["url"] for group in repos.values() for repo in group)
    urls.update(archive.keys())
    for it in items:
        urls.add(it["url"])
        urls.update(r["url"] for r in it["refs"] + it["fixes"])
    valid = check_links(urls)
    for it in items:
        it["sourceLinkVerified"] = it.get("url", "") in valid
    for info in cves.values():
        if info["url"] not in valid:
            del info["url"]

    # Non eliminiamo mai una notizia o un annuncio perché il controllo link
    # è temporaneamente fallito o bloccato: si perderebbe informazione utile.
    if not items:
        raise RuntimeError("Nessuna fonte verificata, mantengo il data.js precedente")
    used = {c for it in items for c in it.get("cve", [])}
    for cve in set(cves) - used:
        del cves[cve]
    for it in items:
        ids = it.get("cve", [])
        seen = {link_key(it["url"]), *(link_key(NVD + c) for c in ids)}
        candidates = {}
        def add_candidate(cve, url, repo):
            origin = repo.get("origin") or "PoC-in-GitHub"
            repo = dict(repo, origin=origin)
            key = link_key(url)
            if key in candidates:
                cves, old = candidates[key]
                if cve not in cves:
                    cves.append(cve)
                origins = list(dict.fromkeys([*(old.get("origins") or [old.get("origin") or "PoC-in-GitHub"]), origin]))
                old["origins"] = origins
                old["origin"] = min(origins, key=lambda x: EXTRA_ORIGIN_RANK.get(x, 99))
                if not old.get("title") and repo.get("title"):
                    old["title"] = repo["title"]
                return
            candidates[key] = ([cve], repo)
        for cve in ids:
            for repo in repos.get(cve, []):
                if repo["url"] in valid and link_key(repo["url"]) not in seen:
                    entry = archive.get(repo["url"]) or {}
                    local = entry.get("local")
                    if local and not os.path.exists(os.path.join(ROOT, local)):
                        local = ""
                    add_candidate(cve, repo["url"], {
                        "url": repo["url"], "name": repo["name"], "stars": repo["stars"],
                        "origin": repo.get("origin") or entry.get("origin") or "PoC-in-GitHub",
                        "title": repo.get("title") or "",
                        "remote_alive": True,
                        **({"local": local, "captured_at": entry.get("captured_at") or "",
                            "captured_time": entry.get("captured_time") or "",
                            "archive_url": entry.get("archive_url") or "",
                            "archive_uid": entry.get("archive_uid") or "",
                            "archive_key": entry.get("archive_key") or "",
                            "archive_sha256": entry.get("archive_sha256") or ""} if local else {})
                    })
            if not skip_poc:
                for archived in archived_by_cve.get(cve, []):
                    if link_key(archived["url"]) in seen:
                        continue
                    add_candidate(cve, archived["url"], {
                        "url": archived["url"], "name": archived["name"], "stars": archived["stars"],
                        "origin": archived.get("origin") or "PoC-in-GitHub",
                        "title": archived.get("title") or "",
                        "local": archived["local"], "captured_at": archived["captured_at"],
                        "captured_time": archived.get("captured_time") or "",
                        "archive_url": archived.get("archive_url") or "",
                        "archive_uid": archived.get("archive_uid") or "",
                        "archive_key": archived.get("archive_key") or "",
                        "archive_sha256": archived.get("archive_sha256") or "",
                        "remote_alive": archived["url"] in valid
                    })
        if candidates:
            ordered = sorted(candidates.values(), key=lambda pair: (
                0 if pair[1].get("remote_alive", True) else 1, -pair[1]["stars"], pair[1]["name"]))
            first_cves, repo = ordered[0]
            def poc_entry(cs, r):
                out = {"url": r["url"], "repo": r["name"], "stars": r["stars"], "cve": cs[0],
                       "origin": r.get("origin") or "PoC-in-GitHub",
                       "remote_alive": bool(r.get("remote_alive", True))}
                if r.get("title"):
                    out["title"] = r["title"]
                if r.get("origins"):
                    out["origins"] = r["origins"]
                if len(cs) > 1:
                    out["cves"] = cs
                if r.get("local"):
                    out["local"] = r["local"]
                    out["captured_at"] = r.get("captured_at") or ""
                    out["captured_time"] = r.get("captured_time") or ""
                if r.get("archive_url"):
                    out["archive_url"] = r.get("archive_url")
                    out["archive_uid"] = r.get("archive_uid") or ""
                    out["archive_key"] = r.get("archive_key") or ""
                    out["archive_sha256"] = r.get("archive_sha256") or ""
                return out
            it["pocs"] = [poc_entry(cs, r) for cs, r in ordered]
            it["poc"] = {"available": True, "url": repo["url"], "repo": repo["name"],
                         "stars": repo["stars"], "count": len(ordered), "cve": first_cves[0],
                         "origin": repo.get("origin") or "PoC-in-GitHub",
                         "remote_alive": bool(repo.get("remote_alive", True))}
            if repo.get("local"):
                it["poc"]["local"] = repo["local"]
                it["poc"]["captured_at"] = repo.get("captured_at") or ""
                it["poc"]["captured_time"] = repo.get("captured_time") or ""
            if repo.get("archive_url"):
                it["poc"]["archive_url"] = repo["archive_url"]
                it["poc"]["archive_uid"] = repo.get("archive_uid") or ""
                it["poc"]["archive_key"] = repo.get("archive_key") or ""
                it["poc"]["archive_sha256"] = repo.get("archive_sha256") or ""
            for _, r in ordered:
                seen.add(link_key(r["url"]))
        elif ids and not skip_poc:
            it["poc"] = {"available": False}
            it["pocs"] = []
        # Un link per CVE e tipo, dando precedenza ai riferimenti CNA rispetto alle refs generiche.
        fixes = {}
        for fix in it["fixes"]:
            url, kind = fix["url"], fix["kind"]
            slot = (fix.get("cve"), kind)
            if url in valid and link_key(url) not in seen and slot not in fixes:
                fixes[slot] = fix
                seen.add(link_key(url))
        it["fixes"] = [fix for kind in FIX_LABELS for (_, k), fix in fixes.items() if k == kind]
        refs = []
        for ref in it["refs"]:
            if ref["url"] in valid and link_key(ref["url"]) not in seen:
                refs.append(ref)
                seen.add(link_key(ref["url"]))
        it["refs"] = refs
    return {name: url for name, url in SITE_LINKS.items() if url in valid}


_STORY_WORDS = {
    "cve": "CVE", "kev": "KEV", "cisa": "CISA", "php": "PHP", "sql": "SQL", "iis": "IIS",
    "rce": "RCE", "esg": "ESG", "vpn": "VPN", "ai": "AI", "llm": "LLM", "soc": "SOC",
    "azure": "Azure", "windows": "Windows", "linux": "Linux", "android": "Android",
    "apple": "Apple", "google": "Google", "microsoft": "Microsoft", "cisco": "Cisco",
    "vmware": "VMware", "oracle": "Oracle", "sap": "SAP", "mitel": "Mitel",
    "barracuda": "Barracuda", "fortinet": "Fortinet", "citrix": "Citrix", "samsung": "Samsung",
    "tiktok": "TikTok", "facebook": "Facebook", "whatsapp": "WhatsApp", "meta": "Meta",
    "konami": "Konami", "eurostar": "Eurostar", "booking.com": "Booking.com", "1password": "1Password",
    "post-quantum": "Post-quantum", "muse": "Meta Muse",
}


def _story_label(subject):
    words = []
    for word in str(subject or "").split():
        low = word.lower()
        if low in _STORY_WORDS:
            words.append(_STORY_WORDS[low])
        elif re.fullmatch(r"cve-\d{4}-\d{4,}", low):
            words.append(low.upper())
        else:
            words.append(word[:1].upper() + word[1:])
    return " ".join(words).strip()


def auto_cluster_stories(items, story_rank=None):
    """Cluster active items by shared CVE and semantic subject, without regex lists."""
    story_rank = story_rank or {}
    active = [it for it in items if not it.get("scartata")]
    parent = {it["id"]: it["id"] for it in active}

    def find(value):
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_cve = {}
    for it in active:
        for cve in it.get("cve") or []:
            if cve in by_cve:
                union(it["id"], by_cve[cve])
            else:
                by_cve[cve] = it["id"]

    generic_subjects = {"news", "cybersecurity", "security", "vulnerability", "vulnerabilities",
                        "breach", "malware", "update", "advisory", "attack", "exploit", "research"}
    by_subject = {}
    for it in active:
        subject = re.sub(r"[^a-z0-9]+", " ", str((it.get("editorial") or {}).get("story_subject") or "").lower()).strip()
        if len(subject) < 5 or subject in generic_subjects:
            continue
        try:
            dt = datetime.date.fromisoformat(it.get("date") or "")
            week = "%s-W%02d" % dt.isocalendar()[:2]
        except ValueError:
            week = (it.get("date") or "")[:7]
        key = (subject, week)
        if key in by_subject:
            union(it["id"], by_subject[key])
        else:
            by_subject[key] = it["id"]

    groups = {}
    for it in active:
        groups.setdefault(find(it["id"]), []).append(it)
    for it in items:
        it.pop("story", None)
    stories = []
    for root_id, members in groups.items():
        if len(members) < 2:
            continue
        def branch(x):
            return (0 if x.get("breaking") else 1, 0 if x.get("hot") else 1,
                    story_rank.get(x["source"], 99), -float(x.get("added") or 0))
        members.sort(key=branch)
        max_members = max(2, STORY_MAX)
        kept = members[:max_members]
        main = kept[0]
        subject = ""
        for member in kept:
            candidate = str((member.get("editorial") or {}).get("story_subject") or "").strip()
            if candidate:
                subject = candidate
                break
        if subject:
            label = _story_label(subject)
            label_en = label
        else:
            label = main.get("title_it") or main.get("title") or "Vicenda"
            label_en = main.get("title") or label
        key_bits = [main.get("source") or "", (main.get("title") or "")[:80], str(main.get("date") or "")]
        sid = "auto-" + hashlib.sha1("|".join(key_bits).encode("utf-8")).hexdigest()[:8]
        while any(story["id"] == sid for story in stories):
            sid += "x"
        for member in kept:
            member["story"] = sid
        stories.append({"id": sid, "label": label, "label_en": label_en,
                        "main": main["id"], "items": [m["id"] for m in kept]})
    stories.sort(key=lambda story: max((it.get("added") or 0) for it in items if it.get("story") == story["id"]), reverse=True)
    return stories


# --- Costruzione dataset ----------------------------------------------------

GENERIC_SOURCES = {"hackernews", "githubsecurity", "cloudflareblog", "bleeping_mobile"}
# Annunci e avvisi istituzionali non vanno mai persi o filtrati come rumore.
ADVISORY_SOURCES = {"cisa", "certagid", "cisanews", "kev"}
ANNOUNCEMENT_RX = re.compile(r"cve-\d{4}-\d{4,}|advisory|avviso|annuncio|announce|kev|hotfix|patch|security update|vulnerab", re.I)

def build(cache_dir=None, skip_poc=False):
    raw = load_feeds(cache_dir)
    all_items = []
    for name, data in raw.items():
        all_items.extend(parse_feed(name, data))

    pool = []
    seen_keys = set()
    seen_hn = set()
    for it in all_items:
        if not it["dt"]:
            continue
        if not NOW - datetime.timedelta(days=ARCHIVE_DAYS) <= it["dt"] <= NOW:
            continue
        title = it["title"].strip()
        if not title or not it["url"]:
            continue
        if it["source"] not in ADVISORY_SOURCES and not ANNOUNCEMENT_RX.search(title) and JUNK_RX.search(title):
            continue
        if it["source"] in GENERIC_SOURCES and not RELEVANCE_RX.search(title + " " + it.get("desc", "")):
            continue
        # scarta link di tag Google News e titoli senza contenuto
        if re.search(r"All posts tagged", title, re.I):
            continue
        norm = re.sub(r"[^a-z0-9 ]", "", title.lower())
        key = (it["source"], norm)
        hn_id = hn_item_id(it)
        if key in seen_keys or (hn_id and hn_id in seen_hn):
            continue
        seen_keys.add(key)
        if hn_id:
            seen_hn.add(hn_id)
        it["_norm"] = norm
        it["_sig"] = " ".join(sorted(set(norm.split())))
        it["cat"] = classify(it)
        it["cats"] = classify_categories(it, it["cat"])
        it["genre"] = genre_for(it, it["cat"])
        it["story"] = None
        it["low"] = era_scartata(it, it["cat"])
        it["forced"] = bool(FORCED_RX.search(title))
        if it["forced"] and not hn_off_topic(it, it["cat"]):
            it["low"] = False
        it["hot"] = False
        it["breaking"] = False
        pool.append(it)

    # dedupe per titolo quasi identico tra fonti diverse (stessa storia: tieni fino a 3 fonti)
    uniq = []
    by_sig = {}
    for it in sorted(pool, key=lambda x: x["dt"], reverse=True):
        group = by_sig.setdefault(it["_sig"], [])
        if any(row["source"] == it["source"] for row in group) or len(group) >= 3:
            continue
        group.append(it)
        uniq.append(it)

    story_rank = {s: i for i, s in enumerate(STORY_PRIORITY)}

    # storie: main + fino a STORY_MAX-1 correlati
    story_buckets = {}
    for it in uniq:
        if it["story"]:
            story_buckets.setdefault(it["story"], []).append(it)
    story_main = {}
    forced = {id(it) for it in uniq if it.get("forced")}
    for sid, items in story_buckets.items():
        items.sort(key=lambda x: (0 if x["breaking"] else 1, 0 if x["hot"] else 1,
                                  story_rank.get(x["source"], 99), -x["dt"].timestamp()))
        keep = items[:STORY_MAX]
        for i, it in enumerate(keep):
            forced.add(id(it))
        story_main[sid] = keep[0]
        # Gli extra restano nella storia ma non vengono forzati; il taglio avviene in uscita.

    # forza gli advisory ICS più recenti di CISA e un nucleo di ricerca/strumenti
    cisa_forced = sorted([it for it in uniq if it["source"] == "cisa" and it["cat"] == "ot" and not it["low"]],
                         key=lambda x: -x["dt"].timestamp())[:8]
    forced |= {id(it) for it in cisa_forced}
    for it in cisa_forced:
        it["forced"] = True

    # forza almeno un paio di voci dalle fonti configurate come prioritarie
    forced_sources = list(LEGACY.get("forced_sources", []))
    for src in forced_sources:
        fresh = [it for it in uniq if it["source"] == src and not it["low"]]
        fresh.sort(key=lambda x: -x["dt"].timestamp())
        for it in fresh[:2]:
            it["forced"] = True
            forced.add(id(it))

    # candidati e scartate
    candidates = [it for it in uniq if not it["low"]]
    def is_important(it):
        return bool(it["hot"] or id(it) in forced or it.get("forced") or re.search(r"CISA Adds (Two|Three|\d+) Known Exploited", it["title"], re.I))

    def rank_item(it):
        return (
            0 if it["breaking"] else 1,
            0 if is_important(it) else 1,
            story_rank.get(it["source"], 99),
            -it["dt"].timestamp(),
        )
    candidates.sort(key=rank_item)

    # Conserva TUTTI i candidati validi: nessun tetto globale o per fonte,
    # così annunci, advisory, CVE e aggiornamenti non vengono mai persi.
    selected = sorted(candidates, key=rank_item)
    selected_ids = {id(it) for it in selected}

    # riserva per l'archivio: qualche notizia più vecchia per allungare la timeline
    old_cut = NOW - datetime.timedelta(days=10)
    older = [it for it in candidates if it not in selected and id(it) not in selected_ids
             and it["dt"] < old_cut and not it["breaking"]]
    older.sort(key=lambda x: (story_rank.get(x["source"], 99), -x["dt"].timestamp()))
    old_counts = {}
    for it in older:
        if len([x for x in selected if x["dt"] < old_cut]) >= 18:
            break
        src = it["source"]
        if old_counts.get(src, 0) >= 2:
            continue
        selected.append(it)
        selected_ids.add(id(it))
        old_counts[src] = old_counts.get(src, 0) + 1

    # scartate: solo notizie a basso segnale (gli avanzi si scartano silenziosamente)
    sc_pool = [it for it in uniq if it["low"] and id(it) not in selected_ids]
    sc_pool.sort(key=lambda x: (-x["dt"].timestamp()))
    scartate = []
    for it in sc_pool:
        # Anche gli scartati restano nel dataset e visibili con «Scartate».
        it["scartata"] = True
        it["story"] = None
        scartate.append(it)

    # Tutti gli avvisi ufficiali della finestra, anche se pubblicati in blocco.
    kev_items = []
    for v in load_recent_kev(cache_dir, NOW.date()):
        cve = v.get("cveID", "")
        title = f"CISA KEV: {v.get('vendorProject','')} {v.get('product','')} - {cve}"
        dt = datetime.datetime.fromisoformat(v.get("dateAdded", "2026-12-01") + "T12:00:00+00:00")
        due = v.get("dueDate", "")
        why = (f"{cve} è stata aggiunta al catalogo KEV il {v.get('dateAdded','')}: sfruttamento attivo "
               f"confermato su {v.get('vendorProject','')} {v.get('product','')}. "
               + ("Ransomware noto. " if v.get("knownRansomwareCampaignUse") == "Known" else "")
               + f"Patch obbligatoria entro il {due}. {v.get('shortDescription','')[:170]}")
        why = re.sub(r"\s+", " ", why).strip()
        why_en = (f"{cve} was added to the KEV catalog on {v.get('dateAdded','')}: active exploitation "
                  f"confirmed on {v.get('vendorProject','')} {v.get('product','')}. "
                  + ("Known ransomware use. " if v.get("knownRansomwareCampaignUse") == "Known" else "")
                  + f"Mandatory patch due {due}. {v.get('shortDescription','')[:170]}")
        why_en = re.sub(r"\s+", " ", why_en).strip()
        kev_items.append({
            "source": "kev", "title": title,
            "url": f"https://nvd.nist.gov/vuln/detail/{cve}",
            "dt": dt, "desc": v.get("shortDescription", ""),
            "cat": "vulnerabilita", "genre": "advisory", "story": None,
            "scartata": False, "hot": False, "low": False, "breaking": False,
            "why_override": why,
            "why_override_en": why_en,
            "refs": [
                {"label": "CISA KEV", "url": "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"},
            ],
            "cve": [cve],
        })

    # Output
    items_out = []
    all_final = selected + scartate + kev_items
    all_final.sort(key=lambda x: (-x["dt"].timestamp(), 0 if x.get("breaking") else 1))
    seen_norm = set()
    seen_notes = set()
    for it in all_final:
        title = it["title"].strip()
        if it["source"] != "kev":
            n = re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()
            if n in seen_norm:
                continue
            seen_norm.add(n)
        uid = hashlib.sha1((it["source"] + "|" + title).encode("utf-8")).hexdigest()[:8]
        hot = False
        if it["source"] == "kev":
            hot = False
        why = it.get("why_override") or get_override(title + " " + it.get("desc", ""), CURATED)
        why_en = it.get("why_override_en") or get_override(title + " " + it.get("desc", ""), CURATED_EN)
        if it["source"] == "cisa" and "Known Exploited Vulnerabilit" in title:
            # Una voce del catalogo può citare più prodotti nella stessa descrizione.
            why = "CISA ha aggiornato il catalogo KEV. Consulta le schede delle CVE e le indicazioni dei produttori per verificare le versioni interessate."
            why_en = "CISA has updated the KEV catalog. Check the CVE records and vendor guidance for affected versions."
        if not why:
            if it["source"] == "cisa":
                cves = re.findall(r"CVE-\d{4}-\d{4,}", it.get("desc", ""))
                why = ("Advisory di CISA su " + title + " (sistemi OT/ICS). "
                       + ("CVE interessate: " + ", ".join(dict.fromkeys(cves)) + ". " if cves else "")
                       + "Verificare versioni affette e applicare le mitigazioni indicate.")
                why_en = ("CISA advisory on " + title + " (OT/ICS systems). "
                          + ("Affected CVEs: " + ", ".join(dict.fromkeys(cves)) + ". " if cves else "")
                          + "Check affected versions and apply the recommended mitigations.")
            elif it["source"] in ("certagid", "cybersecurity360"):
                why = it.get("desc", "")
                why = why[:240].rsplit(" ", 1)[0] + "…" if len(why) > 240 else why
                why_en = why
            else:
                d = it.get("desc", "")
                d = re.sub(r"(Learn more|Read more|The post .* appeared first on .*)$", "", d).strip()
                why = d[:230].rsplit(" ", 1)[0] + "…" if len(d) > 230 else d
                why_en = why
        elif not why_en:
            why_en = why
        note = get_override(title, NOTES)
        note_en = get_override(title, NOTES_EN)
        if note in seen_notes:
            note = None
        elif note:
            seen_notes.add(note)
        if note and not note_en:
            note_en = note
        cves = list(dict.fromkeys(re.findall(r"CVE-\d{4}-\d{4,}", title + " " + it.get("desc", ""))))[:4]
        if cves:
            it["cve"] = cves
        refs = it.get("refs", [])
        vendor = detect_vendor(title + " " + it.get("desc", ""))
        item = {
            "id": uid,
            "title": title,
            "url": it["url"],
            "source": it["source"],
            "cat": it["cat"],
            "cats": list(dict.fromkeys(it.get("cats") or [it["cat"]])),
            "genre": it["genre"],
            "date": it["dt"].strftime("%Y-%m-%d"),
            "added": int(it["dt"].timestamp()),
            "why": re.sub(r"\s+", " ", why or "").strip(),
            "why_en": re.sub(r"\s+", " ", why_en or why or "").strip(),
            "hot": hot,
            "scartata": bool(it.get("scartata")),
            "story": it.get("story") if not it.get("scartata") else None,
            "refs": refs,
        }
        headline = get_override(title, HEADLINES_IT)
        if headline:
            item["title_it"] = headline
        if note and not item["scartata"]:
            item["note"] = note
            item["note_en"] = re.sub(r"\s+", " ", note_en or note).strip()
        if it.get("breaking") and not item["scartata"]:
            item["breaking"] = True
        if vendor:
            item["vendor"] = vendor
        if cves:
            item["cve"] = cves
        items_out.append(item)

    # Riporta le notizie con PoC uscite dai feed e rivaluta tutti i link.
    if not skip_poc and items_out:
        try:
            old = read_snapshot(os.path.join(ROOT, "data.js"))
        except (OSError, ValueError, IndexError):
            old = {"items": []}
        ids = {it["id"] for it in items_out}
        hn_ids = {value for it in items_out if (value := hn_item_id(it))}
        cutoff = (NOW.date() - datetime.timedelta(days=ARCHIVE_DAYS)).isoformat()
        # Conserva lo snapshot precedente: se un feed fallisce o risponde
        # parzialmente non perdiamo notizie, advisory o annunci già raccolti.
        archived = 0
        for it in old["items"]:
            if it["id"] in ids or it["date"] < cutoff:
                continue
            if it["source"] not in FEEDS and it["source"] != "kev":
                continue
            hn_id = hn_item_id(it)
            if hn_id and hn_id in hn_ids:
                continue
            if hn_id:
                hn_ids.add(hn_id)
            kept = dict(it)
            if not kept.get("cats"):
                kept["cats"] = classify_categories(kept, kept["cat"],
                    " ".join([kept.get("why", ""), kept.get("why_en", "")]))
            if hn_off_topic(kept, kept["cat"]):
                kept.update(scartata=True, story=None, hot=False)
                kept.pop("breaking", None)
                kept.pop("note", None)
                kept.pop("note_en", None)
            for key in ("poc", "pocs", "severity", "cvss", "fixes"):
                kept.pop(key, None)
            items_out.append(kept)
            archived += 1
        if archived:
            print(f"  archivio: {archived} notizie conservate dallo snapshot precedente", file=sys.stderr)
        items_out.sort(key=lambda it: -it["added"])

    cve_map = enrich_severity(items_out)
    links = verify_items(items_out, cve_map, skip_poc)
    for it in items_out:
        if it.get("pocs") or it.get("poc", {}).get("available"):
            cats = list(dict.fromkeys([*(it.get("cats") or [it["cat"]]), "redteam"]))
            it["cats"] = [it["cat"]] + sorted((c for c in cats if c != it["cat"]),
                key=lambda c: {x[0]: i for i, x in enumerate(CATS)}.get(c, 99))

    # Policy editoriale: punteggio, selezione, HOT e Breaking da segnali
    # strutturati + cache LLM zero-shot opzionale.
    refresh_editorial_policy({"items": items_out}, now=NOW, log=print)

    # storie: clustering automatico per CVE condivisi e oggetto semantico
    stories = auto_cluster_stories(items_out, story_rank)

    # categorie, generi, fonti
    all_item_cats = {c for it in items_out for c in (it.get("cats") or [it["cat"]])}
    used_cats = all_item_cats | {it["cat"] for it in items_out}
    used_genres = {it["genre"] for it in items_out}
    used_sources = sorted({it["source"] for it in items_out})
    sources_meta = []
    for key in used_sources:
        if key == "kev":
            name, badge, site = "CISA KEV", "KEV", "cisa.gov"
        else:
            _, name, badge, _, site = FEEDS[key]
        meta = SOURCE_CONFIG.get(key, {})
        sources_meta.append({"id": key, "name": name, "badge": BADGE.get(key, badge), "site": site,
                             "kind": meta.get("kind", "specialist_press"),
                             "role": meta.get("role", "reporting"),
                             "weight": meta.get("weight", 65),
                             "commercial_interest": bool(meta.get("commercial_interest")),
                             "languages": meta.get("languages", ["en"])})
    # ordine fonti per numero di notizie (lasciamo i conteggi al client)
    data = {
        "generatedAt": NOW.isoformat().replace("+00:00", "Z"),
        "generatedLabel": f"{NOW.day} {MESI_BREVE[NOW.month - 1]}, {NOW:%H:%M}",
        "newest": max(it["added"] for it in items_out),
        "categories": [{"id": c[0], "label": c[1], "icon": c[2]} for c in CATS if c[0] in used_cats],
        "genres": [{"id": g[0], "label": g[1], "icon": g[2]} for g in GENRES if g[0] in used_genres],
        "sources": sources_meta,
        "stories": stories,
        "links": links,
        "cves": cve_map,
        "overrides": EDITORIAL_OVERRIDES,
        "items": items_out,
    }
    edit_mailing_list_leads(data)
    data = strip_dashes_deep(data)
    for it in data["items"]:
        assert it["cat"] in used_cats, (it["cat"], it["title"])
        assert all(c in used_cats for c in (it.get("cats") or [])), (it.get("cats"), it["title"])
        assert it["source"] in {s["id"] for s in sources_meta}, it["source"]
    return data

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=None, help="cartella con feed_*.xml già scaricati")
    ap.add_argument("--out", default=os.path.join(ROOT, "data.js"))
    ap.add_argument("--skip-poc", action="store_true", help="non interrogare PoC-in-GitHub")
    ap.add_argument("--check-links", action="store_true", help="controlla solo gli URL pubblicati in data.js")
    args = ap.parse_args()
    if args.check_links:
        urls = published_urls(read_snapshot(args.out))
        if check_links(urls) != urls:
            raise SystemExit(1)
        return
    data = build(args.cache, skip_poc=args.skip_poc)
    from reader_english import localize
    try:
        previous = read_snapshot(args.out)
    except (OSError, ValueError, IndexError):
        previous = {}
    print("English reader copy:", localize(data, previous))
    if not args.cache:
        from catalog_status import refresh_status
        refresh_status(data, previous)
    js = "// Generato da scripts/build_data.py - non modificare a mano.\nwindow.OBS_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n"
    # Il polling deve leggere uno snapshot intero anche durante l'aggiornamento.
    tmp = f"{args.out}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(js)
        os.replace(tmp, args.out)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    print(f"{len(published_urls(data))} URL pubblicati")
    items = data["items"]
    print(f"data.js: {len(items)} notizie, {sum(1 for i in items if i['hot'])} da non perdere, "
          f"{sum(1 for i in items if i['scartata'])} scartate, {len(data['stories'])} storie, "
          f"{len(data['sources'])} fonti, {len(data['categories'])} categorie")
    print("categorie:", dict(Counter(i["cat"] for i in items)))
    print("fonti:", dict(Counter(i["source"] for i in items)))
    print("scartate:", sum(1 for i in items if i["scartata"]), "| hot:", sum(1 for i in items if i["hot"]),
          "| breaking:", sum(1 for i in items if i.get("breaking")),
          "| poc:", sum(1 for i in items if (i.get("poc") or {}).get("available")),
          "| cve con poc:", sum(1 for i in items if i.get("poc") and "cve" in (i.get("poc") or {})),
          "| severity:", {k: sum(1 for i in items if i.get("severity") == k) for k in ("critical", "high", "medium", "low", "unknown") if any(i.get("severity") == k for i in items)})

if __name__ == "__main__":
    main()
