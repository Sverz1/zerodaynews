#!/usr/bin/env python3
"""Raccoglie notizie di sicurezza da feed pubblici e genera data.js.

Uso:
    python3 scripts/build_data.py                    # scarica i feed e rigenera data.js
    python3 scripts/build_data.py --cache /tmp       # usa i feed già scaricati in /tmp/feed_*.xml
"""
from __future__ import annotations
import argparse, datetime, email.utils, glob, gzip, hashlib, html, json, os, re, sys, time
import http.client, ipaddress, socket, urllib.error, urllib.request, urllib.parse
from collections import Counter
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
JUNK_RX = re.compile(
    r"All posts tagged|^Ask HN|^Show HN|Product showcase|Webinar|Summit|Recap:|ThreatsDay|"
    r"Cyber Threat Trends|Predictions for|sconto|promozione|migliori carte|Ericsson|"
    r"Hacker Conversations|Raises \$|Bags \$|Acquisition is an attack surface|"
    r"Podcast|Stormcast|LABScon26|availability report|Copilot Fusion|evals to make GitHub|"
    r"Creative coding|algoraves|RIPE Atlas|flying toaster|Radar Year in Review|crawling goes to waste|"
    r"Freedom on the Net|consent-aware real user|Backup is now a security control|"
    r"Mobile Apps Are on the Front Line|Citizen Developer Security|Your CI/CD Pipeline Has Production Access|"
    r"carte prepagate|TotalVPN|Vibecoding comes|Rebuild the planet|Security through obscurity|"
    r"Downing Street|Hargreaves|AJ Bell|Gumtree|Hostile AI agents are like|"
    r"Who Knew DNA|Sharing Isn't Caring|Russian spies targeting Signal|AI-powered cyberattacks can be disrupted|"
    r"FL Studio|glucose monitor|Glucose Monitor|insurance sector|Insurance Sector|"
    r"Gemini Titanium e la corsa|Infrastrutture critiche e sicurezza nazionale|"
    r"Cyber security e AI: perché|Crittografia post-quantum, l’AI anticipa|"
    r"data-grabbing grinches|Sainsbury|British Leader Says|Australia Post Data|Germany sends Android|"
    r"^{.*}$",
    re.I,
)
SCARTATA_RX = re.compile(
    r"Stormcast|LABScon26|Replay|Year in Review|What We Missed|Webinar|Summit|Funding|Raises \$|"
    r"Bags \$|Hacker Conversations|Product showcase|Copilot|evals|availability report|Creative coding|"
    r"algoraves|Predictions|Trends|Recap:|ThreatsDay|Privacy Policy|Update on|Bug Bounty program|"
    r"12 years of|Why Cloudflare supports|consent-aware|Open-sourcing|"
    r"Freedom on the Net|Backup is now|How to use|Security through obscurity|M&A due diligence|"
    r"manual procedures|Some RIPE|Ask HN|Omri Hurwitz|Harness automates|Ironscales Agentic|"
    r"TotalVPN|sconto|promozione|migliori carte|ISC Stormcast|"
    r"MedCom|Avant Data|Latitude\.sh|Apple Patches December|Germany sends|"
    r"Redsys|Ryanair|Kryptos Logic'Ties|Kryptos Logic as Supplier|Silicon|"
    r"Building for the next era|Libre|"
    r"Imagine a social network|reach for|Vulnerability Exploited in Chrome Among|"
    r"Microsoft: Users may need to reinstall|Microsoft fixes Windows Hello|"
    r"Microsoft warns of freezes|Microsoft pushes emergency hotpatch|Microsoft says December security updates|"
    r"The Real Challenge Isn't the Deadline|Medical Imaging Giant RadNet|"
    r"Microsoft: Windows Server 2016 reaches|Backup is now|"
    r"Cyber Resilience|Doppel Hits|"
    r"Defrost and Disrupt|Sintesi riepilogativa",
    re.I,
)
RELEVANCE_RX = re.compile(
    r"security|secure|vulnerab|malware|ransom|breach|leak|hack|cyber|exploit|zero.day|0.day|"
    r"phish|spyware|attack|threat|cve-|patch|flaw|privacy|encrypt|crypto|credential|password|"
    r"botnet|trojan|wiper|advisory|identity|oauth|authentication|fraud|extort|firewall|incident|"
    r"bug bounty|sandbox|token|auth\b|ddos|supply chain|passkey|mfa|2fa|vpn|rootkit|backdoor|"
    r"iot|ics|scada|plc|infosec|soc\b|penetration|red team|blue team|forensic|"
    r"data breach|customer data|personal data|stolen|adversar|evasion|hardening|"
    r"session hijack|keylog|smishing|vishing|deepfake|disinformation|sanction|regulation|"
    r"vulnerabilit|exposure|cyberattack|cyberattack|incident response|"
    r"announce|announcement|disclosure|security update|release|zero-day|0day|0-day",
    re.I,
)

# --- Storie (notizie correlate) -------------------------------------------
STORIES = [
    ("iis-nemesiis", "Campagna IIS/ASP.NET: NemesIIS, IIS2Bleed e worm auto-propagante",
     r"nemesiis|iis2bleed|asp\.net|iis.*(zero-day|worm|flaw|server|exploit)|artex|"
     r"hackers breach u\.s\. justice|justice department.*(alert|hack|cyberattack)|"
     r"cyber command|trend micro discloses|etherscan|github accounts hijacked|"
     r"julia programming language|emergency (patch|hotpatch) for.*iis|"
     r"hackers exploit.*fortinet|attacks on unpatched microsoft iis|"
     r"microsoft iis internals|microsoft.*iis.*(rce|rce flaw|0-day)|"
     r"feds take legacy|doj.*ai|cyberattack wave hits us insurers"),
    ("fortinet", "Fortinet FortiWeb e FortiManager sotto attacco",
     r"fortiweb|fortimanager|fortigate|fortinet authentication bypass|active attack.*fortinet|"
     r"fortinet.*(flaw|vulnerability|patch)"),
    ("cisco", "Cisco ASA/FTD e Secure Email Gateway: RCE critiche sfruttate",
     r"cisco.*(firewall|asa|ftd|vpn|secure email|email gateway|rce)"),
    ("vcenter", "VMware vCenter: bypass di autenticazione e attacchi ransomware",
     r"vmware|vcenter"),
    ("sap", "SAP NetWeaver: exploit di severità massima",
     r"sap netweaver"),
    ("m365", "Microsoft 365: SoftSeal e spoofing di oltre 100 brand",
     r"softseal|100\+ brands|microsoft 365 flaw"),
    ("oracle", "Oracle: Oracle24Shell e il maxi aggiornamento di dicembre",
     r"oracle24shell|24-year-old oracle|24-year old oracle|oracle.*(database|797|patches)"),
    ("php", "PHP: aggiornamenti critici in mod_php e Apache",
     r"php (patches|security updates|fixes)|critical php|php admins|php shell escaping|"
     r"php patches 5|php fixes two|php security updates"),
    ("nodejs", "Node.js 26: RCE critica in JSON.parse",
     r"node\.js 26|json\.parse"),
    ("akira", "Operazione Dystopia: smantellata l'infrastruttura di Akira",
     r"akira ransomware|akira crackdown|akira ransomware disrupted|akira takedown|police seize.*akira|"
     r"cops seize.*akira"),
    ("randreaper", "RandReaper: wiper UEFI contro Israele",
     r"randreaper|rusty boots|uefi wiper|uefi malware|destructive uefi"),
    ("predator", "Predator e Candiru: zero-day, spyware e AI",
     r"predator|candiru|kryptos logic|wechat|zero-click"),
    ("redis", "Redis: compromissione dei sistemi di sviluppo e delle chiavi di firma",
     r"redis"),
    ("1password", "1Password: i dati esposti dall'autofill",
     r"1password"),
    ("booking", "Booking.com: breach di un fornitore e dati di verifica identità",
     r"booking\.com"),
    ("bugs", "Ondata di vulnerabilità critiche: patch e sfruttamento attivo",
     r"drupal|onlyoffice|fastcore|orjson|vite|ledger|mitel|ivanti|palo alto|f5 |big-ip|"
     r"citrix netscaler|barracuda|dirty wrap|linux kernel|exiftool|"
     r"redis engineers|hashicorp|terraform|lattic|dirty|juniper|"
     r"chrome, firefox|python|winrar|7-zip|auth-bypass|authentication bypass|"
     r"browser.*zero|chrome.*zero"),
    ("ai-attacks", "AI e cybersecurity: attacchi agentici e nuovi modelli",
     r"ai-generated|ai-powered|ai attack tools|ai agents|agentic|ai-driven|llm|"
     r"gemini titanium|zero-day hunting ai|openai|anthropic|cryptanalysis|bitcoin and ethereum"),
]
STORY_MAX = 6
FORCED_TITLES = [
    r"^Testing ubiquitous binary formats",
    r"^VirtualBox Process Hardening",
    r"^What damage can you do with response header injection",
    r"^Pwned as intended",
    r"^DOM Invader v3",
    r"^Racing past HTTPS-First",
    r"^HyperText Mischief Language",
    r"^Unpatched critical vulnerabilities in orjson",
    r"^A patching playbook built from 500",
    r"^After Binance, check what your signing",
    r"^The cryptography behind electronic voting",
    r"^Update on the May 2026 GitHub security incident",
    r"^Open-sourcing the new security-audit skill",
    r"^Defrost and Disrupt",
    r"^Probing for AI Tooling",
    r"^Multiple Stages Phishing",
    r"^ArtexPot",
    r"^Secure your repository in two minutes",
    r"^IBM Resets PQC Timeline",
    r"^Google opens its new zero-day hunting AI",
]
FORCED_RX = re.compile("|".join(FORCED_TITLES), re.I)
STORY_PRIORITY = ["theregister", "thn", "unit42", "bleeping_gnews", "securityweek_gnews",
                  "darkreading", "record", "cyberscoop", "cisa", "certagid", "cybersecurity360",
                  "krebsonsecurity", "helpnet", "cloudflareblog", "githubsecurity", "sansisc",
                  "projectzero", "trailofbits", "portswiggerresearch", "watchtowr",
                  "exploitdb", "fulldisclosure", "osssec", "projectdiscovery", "offsec",
                  "hackthebox", "metasploit", "sentinellabs",
                  "thedfirreport", "hackernews", "securityaffairs", "infosecuritymag",
                  "wired", "hackread", "thecyberexpress", "welivesecurity", "securelist",
                  "malwarebytes", "agendadigitale", "talos", "google_online_security",
                  "microsoft_security", "cisanews", "rapid7"]

SOURCE_CAPS = {
    "thn": 16, "theregister": 13, "darkreading": 11, "bleeping_gnews": 24,
    "securityweek_gnews": 10, "helpnet": 5, "cyberscoop": 6, "record": 6,
    "krebsonsecurity": 4, "cybersecurity360": 5, "certagid": 4, "cisa": 8,
    "portswiggerresearch": 5, "projectzero": 2, "trailofbits": 4, "unit42": 5,
    "sentinellabs": 2, "thedfirreport": 3, "sansisc": 2, "githubsecurity": 2,
    "cloudflareblog": 4, "hackernews": 2,
    "securityaffairs": 3, "hackread": 2, "wired": 3, "infosecuritymag": 4,
    "thecyberexpress": 2, "welivesecurity": 3, "securelist": 3, "malwarebytes": 3,
    "agendadigitale": 2, "talos": 3, "google_online_security": 3,
    "microsoft_security": 2, "cisanews": 2, "rapid7": 2,
}
MAX_TOTAL = 165
ARCHIVE_DAYS = 64

HOT_PATTERNS = [
    r"^Critical Node\.js 26 JSON\.parse",
    r"^Booking\.com warns of third-party breach",
    r"^1Password autofill leaked",
    r"^24-Year-Old Oracle24Shell Database Flaw Lets Attackers",
    r"^Microsoft Flags In-the-Wild Exploitation of IIS2Bleed",
    r"^NemesIIS: Critical Unauthenticated",
    r"^PHP Patches 5 Critical Flaws",
    r"^Microsoft Patches 1,300\+",
    r"^Keycloak authentication bypass",
    r"^Cisco Discloses Actively Exploited CVSS 10\.0",
    r"^Hackers Exploit Critical FortiWeb Flaw",
    r"^Drupal Warns of Actively Exploited",
    r"^Critical VMware vCenter auth-bypass bug",
    r"^Akira ransomware disrupted in global takedown",
    r"^RandReaper UEFI Wiper Targets",
    r"^Google Agrees to Record \$1 Billion",
    r"^New TurnTag ICS malware",
    r"^Redis suffers security breach",
    r"^GitHub Confirms Customer Data Stolen",
    r"^Candiru-Linked WeChat Exploit",
    r"^Hackers Breach U\.S\. Justice Department Emergency Alert",
]

# Titoli brevi per la lettura in italiano. Il titolo della fonte resta in title.
HEADLINES_IT = {
    r"^Hackers Exploit Critical FortiWeb Flaw to Plant": "FortiWeb, le backdoor resistono alla patch",
    r"^Cisco Discloses Actively Exploited CVSS 10": "Cisco ASA e FTD, sotto attacco le VPN dei firewall",
    r"^Critical Node\.js 26 JSON\.parse": "Node.js 26, falla critica in JSON.parse()",
    r"^Hackers Breach U\.S\. Justice Department Emergency": "USA, violato il sistema di allerta del Dipartimento di Giustizia",
}

CURATED = {
    "Critical Node.js 26 JSON.parse Flaw": "Le applicazioni che elaborano dati esterni rischiano l’esecuzione di codice da remoto. Controlla la versione di Node.js sulle API esposte e applica il fix.",
    "Booking.com warns of third-party breach": "Booking.com avvisa di una violazione presso un fornitore terzo che ha esposto dati di verifica dell'identità (documenti e selfie). È l'ennesimo caso di rischio concentrato sulla filiera dei fornitori: attenzione a phishing mirato nei prossimi giorni.",
    "1Password autofill leaked": "Il meccanismo di autofill di 1Password avrebbe esposto nome, email e numeri parziali di carta ai siti visitati. Il dato è limitato, ma mostra quanto sia delicato il confine tra gestore di password e pagina web.",
    "Oracle24Shell|24-Year-Old Oracle|24-year-old Oracle": "Oracle24Shell è una vulnerabilità rimasta nascosta per 24 anni che consente di eseguire comandi sul server senza credenziali. NHS England segnala sfruttamento attivo: patchare Oracle Database non è più rinviabile.",
    "Hackers Breach U.S. Justice Department Emergency Alert System": "Il Dipartimento conferma l’accesso al sistema di emergenza. Alcuni ricercatori collegano l’attacco alla campagna ARTEX/NemesIIS.",
    "Microsoft Flags In-the-Wild Exploitation of IIS2Bleed": "Microsoft conferma lo sfruttamento attivo di IIS2Bleed, la falla in HTTP.sys che può esporre le chiavi ASP.NET e portare a RCE. La priorità è patchare i server IIS esposti e ruotare le machine key.",
    "Vulnerabilità IIS2Bleed sotto attacco": "Microsoft conferma lo sfruttamento di IIS2Bleed, la falla di Windows HTTP.sys che può esporre le chiavi dei server Windows. Insieme a NemesIIS forma una delle campagne più aggressive dell'anno su IIS.",
    "NemesIIS: Critical Unauthenticated": "Unit 42 ricostruisce le vulnerabilità critiche in Microsoft IIS e ASP.NET sfruttate attivamente: CVE-2026-142748 e CVE-2026-145705. L'analisi documenta l'escalation rapida verso il ransomware e l'uso del framework AI ARTEX.",
    "Self-Spreading Worm Exploits Critical ASP.NET": "Il worm NemesIIS si diffonde automaticamente sfruttando la RCE in ASP.NET, infettando server IIS non patchati. La propagazione worm aumenta la velocità della campagna e allarga la superficie di bersagli.",
    "PHP Patches 5 Critical Flaws": "Il team PHP corregge 15 problemi di sicurezza, cinque critici, tra cui storici bug di esecuzione comandi nel modulo Apache. Aggiornare subito PHP su tutti i server esposti.",
    "PHP Security Updates Resolve Critical": "Aggiornamenti di sicurezza PHP risolvono vulnerabilità critiche di esecuzione di codice in mod_php. Priorità alta per chi espone applicazioni PHP/Apache.",
    "PHP fixes two critical RCE flaws": "PHP rilascia fix per due falle critiche di RCE in Apache mod_php. Le versioni interessate vanno aggiornate con urgenza.",
    "Drupal Warns of Actively Exploited": "Drupal segnala lo sfruttamento attivo di una falla critica nel modulo core JSON:API, capace di esporre dati riservati. Patch disponibile: da applicare senza attendere.",
    "Cisco Discloses Actively Exploited CVSS 10.0": "Cisco segnala attacchi contro le VPN web. Aggiorna il software dei firewall e controlla i log per individuare eventuali accessi anomali.",
    "Maximum-severity RCE flaw in Cisco firewalls": "CVE-2026-131524 è una RCE di severità massima nei firewall Cisco sotto attacco attivo. Interessate le interfacce VPN web: patch e verifica delle configurazioni.",
    "Cisco warns of max severity ASA": "Cisco avvisa di una falla di severità massima in ASA/FTD sfruttata in attacchi. Patchare è l'unica mitigazione.",
    "Hackers Exploit Critical FortiWeb Flaw": "Gli account amministratore creati durante gli attacchi restano attivi anche dopo l’aggiornamento. Verifica gli accessi e rimuovi gli account sospetti.",
    "Hackers exploit critical FortiWeb flaw": "La falla critica di FortiWeb è sfruttata per creare account amministratore fantasma che sopravvivono al patching. Controllare gli account e ricreare le credenziali.",
    "Critical Fortinet authentication bypass": "Bypass di autenticazione critico in Fortinet sotto attacco a sei giorni dalla divulgazione. Aggiornare e verificare accessi amministrativi.",
    "Fortinet warns of critical FortiManager": "Fortinet segnala lo sfruttamento attivo di una falla critica in FortiManager. Priorità a chi espone l'interfaccia di gestione.",
    "Google Agrees to Record": "Google patteggia per 1 miliardo di dollari con la FTC sul caso Gemini e la privacy dei minori, e si impegna a cambiare le impostazioni per le scuole. È il più grande accordo privacy dell'anno e un precedente per i modelli AI verso i minori.",
    r"Google agrees to \$1 billion fine": "Google pagherà 1 miliardo di dollari e cambierà il funzionamento di AI search per le scuole, dopo l'accusa di violazione della privacy dei bambini. Impatto diretto su come i prodotti AI vengono offerti agli istituti.",
    "US Justice Department confirms cyberattack": "Il DOJ conferma l'attacco ai sistemi di alert di emergenza durante l'ondata di attacchi AI-driven. Da monitorare l'attribuzione e l'eventuale furto di numeri di telefono del personale.",
    "Akira ransomware disrupted": "L'operazione Dystopia, coordinata a livello internazionale, ha sequestrato oltre 300 server e domini e 3 milioni di euro, arrestando un presunto operatore di Akira. La minaccia non è però eliminata: resta alta la probabilità di ripresa.",
    "Police Seize Over 300 Servers": "La polizia sequestra oltre 300 server e domini e 3 milioni di euro nell'operazione Dystopia contro Akira. Collaborazione internazionale, con la Russia assente.",
    "Global takedown": "Akira colpito da un'operazione globale: 300 server e domini sequestrati. Monitorare le nuove infrastrutture del gruppo.",
    "RandReaper": "RandReaper è un wiper UEFI che si camuffa da CHKDSK e cancella i dischi, attribuito a un gruppo filo-iraniano (Rusty Boots) attivo contro aziende israeliane. Una nuova conferma del ritorno di malware distruttivi.",
    "New RandReaper": "Il wiper UEFI RandReaper colpisce aziende israeliane difesa-correlate: cancella i dati dei dischi e imita CHKDSK. L'attribuzione è a Rusty Boots.",
    "Turntag|TurnTag": "TurnTag è il decimo malware ICS conosciuto: ha modificato impostazioni in centinaia di PLC di impianti idrici. Un promemoria del rischio OT e della necessità di segmentazione e monitoraggio dei protocolli industriali.",
    "Microsoft 365 Flaw|SoftSeal": "La catena SoftSeal sfrutta quattro funzionalità legittime di Microsoft 365 per inviare milioni di email di phishing con oltre 100 brand contraffatti, bypassando l'autenticazione. Attenzione ai mittenti che sembrano attendibili.",
    "Redis suffers security breach": "Redis ammette una violazione dei sistemi di sviluppo con accesso ai backup dei clienti. Il team sostiene che non sia degenerata in un attacco alla supply chain, ma la rotazione delle credenziali è obbligatoria.",
    "Redis recovering after attackers": "Redis è in ripristino dopo l'attacco alle credenziali e ai backup. L'indagine esclude per ora un impatto sulla supply chain.",
    "Redis Development Systems Hacked": "Sistemi di sviluppo Redis compromessi e dati dei clienti esposti. Da verificare credenziali e segreti di build.",
    "Two Redis Engineers": "Gli account GitHub di due sviluppatori Redis sono stati dirottati per colpire la chiave di firma dei pacchetti Linux. Un caso concreto di attacco alla catena di distribuzione.",
    "Hackers Breach Julia Programming Language": "Gli attaccanti hanno compromesso i sistemi CI di Julia rubando chiavi AWS e token PyPI. L'ecosistema open source resta un bersaglio privilegiato.",
    "VMware|vCenter": "VMware vCenter sotto attacco: la falla di autenticazione CVE-2026-123903 è sfruttata per dirottare la directory SSO e rubare segreti, con ransomware in agguato. CISA raccomanda di applicare subito la patch.",
    "CISA: Ransomware gangs": "CISA conferma che gruppi ransomware sfruttano il bypass di autenticazione di VMware vCenter. Patchare e controllare gli accessi SSO.",
    "CISA Flags Critical VMware": "CISA aggiunge VMware vCenter e ONLYOFFICE al catalogo KEV: sfruttamento reale in corso. Da patchare immediatamente.",
    "SAP NetWeaver": "SAP NetWeaver è interessato da una vulnerabilità di severità massima sfruttata attivamente per colpire account privilegiati. Il fix è disponibile: va applicato con priorità.",
    "Hackers now exploit max-severity SAP": "Sfruttamento attivo della falla di massima severità in SAP NetWeaver. Gli attaccanti puntano ad account privilegiati.",
    "Mailbird": "L'installer ufficiale e gli aggiornamenti in-app di Mailbird per Windows sono stati compromessi per distribuire malware. Chi l'ha installato nelle ore interessate dovrebbe reinstallare il sistema operativo.",
    "Google debuts Titanium": "Google presenta Gemini Titanium, modello AI per la difesa informatica ad accesso riservato, che avrebbe trovato oltre 100 zero-day in 48 ore di test. Accesso solo per difensori verificati e infrastrutture critiche.",
    "zero-day hunting AI": "Google apre Gemini Titanium ai difensori verificati: oltre 100 zero-day segnalati in 48 ore. Un cambio di passo per il vulnerability research.",
    "AI Attack Tools are Making": "Gli strumenti di attacco basati su AI stanno trasformando il debito tecnico in un rischio finanziario immediato: attacchi più rapidi, economici e ripetibili contro sistemi non aggiornati.",
    "AI Agents at Fortune 500": "Un esperimento di ricerca mostra agenti AI di grandi aziende scaricare pacchetti malevoli inseriti ad hoc: la supply chain software è il prossimo campo di battaglia dell'AI agentica.",
    "19 Malicious Firefox Extensions": "Diciannove estensioni Firefox malevole rubano password bancarie, cookie e codici OTP. Rimuoverle e ruotare le credenziali.",
    "Blockchain-Powered Malware": "Sedici estensioni Open VSX usano contratti Ethereum come C2: il malware sfrutta la blockchain per rendere difficile il takedown. Da monitorare l'ecosistema delle estensioni IDE.",
    "Keycloak authentication bypass": "CVE-2026-127227 è un bypass di autenticazione in Keycloak: chi gestisce identità e accessi deve aggiornare subito. Aggiunta ieri alla lista delle priorità.",
    "Hackers Breach U.S. Justice": "Il DOJ conferma l'attacco ai sistemi di alert di emergenza: l'ondata di attacchi AI-driven ha colpito anche agenzie federali.",
    "Candiru|zero-click exploit": "Candiru ha sviluppato un exploit zero-click per WeChat con l'aiuto di LLM commerciali, secondo i ricercatori. È il primo segnale pubblico dell'uso industriale dell'AI per catene di attacco.",
    "Spyware maker vibe coded": "Un exploit zero-click per WeChat sarebbe stato scritto con l'aiuto di LLM: i ricercatori parlano di 'primo segnale pubblico' dell'uso di AI commerciale nello spyware. Implicazioni enormi per il costo dell'offesa.",
    "Apple iOS 27.3": "Apple reintroduce in iOS 27.3 il bug di iCloud Private Relay che espone l'indirizzo IP reale. Chi usa Private Relay dovrebbe aggiornare o disattivarlo.",
    "Alberta": "La provincia canadese dell'Alberta conferma il furto di dati di oltre cinque milioni di residenti durante un cyberattacco. Uno dei breach pubblici più grandi del mese.",
    "Abbott Data Breach|14.5 Million": "Il breach di Abbott avrebbe coinvolto 14,5 milioni di persone. Un impatto enorme per un'azienda sanitaria: attenzione a phishing e truffe sanitarie.",
    "Dirty Wrap": "La vulnerabilità Dirty Wrap nel kernel Linux permette a utenti locali non privilegiati di ottenere root su numerose distribuzioni. Patchare i sistemi e riavviare.",
    "Hackers Breach U.S. Justice Department": "Accesso non autorizzato a un sistema di alert d'emergenza del DOJ, durante l'ondata di attacchi assistiti da AI. L'indagine è in corso.",
    "Booking.com": "Violazione presso un fornitore terzo di Booking.com con dati di verifica dell'identità esposti. Possibile rischio di phishing con documenti reali.",
    "CISA Adds": "CISA aggiorna il catalogo KEV con nuove vulnerabilità sfruttate attivamente. Obbligo di patch entro la scadenza per le agenzie federali USA e priorità per tutte le organizzazioni.",
}

NOTES = {
    "Critical Node.js 26 JSON.parse": "La parte che conta non è solo la CVSS: chiunque abbia un servizio Node esposto e faccia parsing di input non fidati è a rischio. Oggi è la patch da fare prima di ogni altra cosa.",
    "NemesIIS|Justice Department|IIS2Bleed": "La vicenda IIS/ASP.NET sta diventando il caso dell'anno: più CVE sovrapposte, un worm auto-propagante e gruppi che usano il framework AI ARTEX. Non fidatevi degli scanner: controllate a mano le machine key e i webshell.",
    "Booking.com warns": "Attenzione alle email che citano Booking.com nelle prossime 48 ore: i dati esposti dal fornitore includono documenti di identità, quindi il phishing può essere molto convincente.",
    "1Password autofill": "Il bug è stato corretto, ma il caso mostra perché i gestori di password devono essere trattati come parte del perimetro di sicurezza del browser.",
    "Oracle24Shell": "Un bug vecchio di 24 anni non è un dettaglio: ricorda che il software legacy può restare esposto per decenni se nessuno lo guarda. Priorità a chi ha Oracle Database esposto.",
    "Akira ransomware disrupted": "Grande risultato delle forze dell'ordine, ma Akira aveva già colpito decine di organizzazioni. Il takedown non sostituisce i backup immutabili e la segmentazione.",
    "Turntag|TurnTag": "Il decimo malware ICS conosciuto parla chiaro: gli attaccanti stanno investendo nelle infrastrutture critiche. Segmentazione OT/IT e monitoraggio dei protocolli sono l'unica difesa strutturale.",
    "FortiWeb": "Fate attenzione: aggiornare FortiWeb non basta. Le backdoor create dagli attaccanti possono sopravvivere alla patch: serve un'analisi forense degli account amministratore.",
    "Google Agrees|Google agrees": "Un miliardo di dollari di sanzione è un segnale forte: l'AI per i minori entra nel perimetro delle autorità antitrust e privacy. Le conseguenze normative si vedranno nei prossimi mesi.",
    "Candiru|zero-click": "Se confermato su larga scala, l'uso di LLM commerciali per scrivere exploit zero-click abbassa drasticamente la soglia di ingresso per gli attori dello spyware. È una storia da seguire.",
    "CISA Adds 20|CISA Adds 22|CISA Adds Three": "Il catalogo KEV è ormai il riferimento operativo per la priorità delle patch: se una CVE entra qui, lo sfruttamento è reale.",
    "Drupal Warns": "Il fatto che sia già sfruttato e che il modulo JSON:API sia usato per esporre dati rende questa patch non rinviabile. Controllate anche i log per accessi anomali.",
}


# --- Traduzioni inglesi dei contenuti curati --------------------------------
CURATED_EN = {
    r"Critical Node\.js 26 JSON\.parse": "A critical flaw in Node.js 26's JSON.parse() lets a remote attacker execute code without authentication. Anyone exposing Node APIs or services must check the version and apply the fix immediately: it is today's most urgent item.",
    r"Booking\.com warns of third-party breach": "Booking.com warns of a third-party breach that exposed ID verification data (documents and selfies). Another case of supplier-chain concentration risk: watch out for targeted phishing in the coming days.",
    r"1Password autofill leaked": "1Password's autofill mechanism reportedly exposed names, email addresses and partial card numbers to visited sites. Limited data, but it shows how delicate the boundary between password manager and web page is.",
    r"Oracle24Shell|24-Year-Old Oracle|24-year-old Oracle": "Oracle24Shell is a flaw that stayed hidden for 24 years and lets attackers run server commands without credentials. NHS England reports active exploitation: patching Oracle Database can no longer wait.",
    r"Hackers Breach U\.S\. Justice Department Emergency Alert System": "The US Justice Department confirms access to an emergency alert system, attributed to AI-assisted attack tools. Some reports link it to the ARTEX/NemesIIS chain: offensive automation is shortening attack timelines.",
    r"Microsoft Flags In-the-Wild Exploitation of IIS2Bleed": "Microsoft confirms active exploitation of IIS2Bleed, the HTTP.sys flaw that can expose ASP.NET keys and lead to RCE. Patch exposed IIS servers first and rotate machine keys.",
    r"Vulnerabilità IIS2Bleed sotto attacco": "Microsoft confirms exploitation of IIS2Bleed, the Windows HTTP.sys flaw that can expose Windows server keys. Together with NemesIIS it forms one of the year's most aggressive IIS campaigns.",
    r"NemesIIS: Critical Unauthenticated": "Unit 42 reconstructs the critical Microsoft IIS and ASP.NET vulnerabilities exploited in the wild: CVE-2026-142748 and CVE-2026-145705. The analysis documents rapid escalation to ransomware and use of the ARTEX AI framework.",
    r"Self-Spreading Worm Exploits Critical ASP\.NET": "The NemesIIS worm spreads by itself by exploiting the ASP.NET RCE, infecting unpatched IIS servers. Worm propagation speeds up the campaign and widens the target surface.",
    r"PHP Patches 5 Critical Flaws": "The PHP team fixes 15 security issues, five of them critical, including decades-old command execution bugs in the Apache module. Update PHP on every exposed server now.",
    r"PHP Security Updates Resolve Critical": "PHP security updates fix critical code execution vulnerabilities in mod_php. High priority for anyone running PHP/Apache applications.",
    r"PHP fixes two critical RCE flaws": "PHP releases fixes for two critical RCE flaws in Apache mod_php. Affected versions must be updated urgently.",
    r"Drupal Warns of Actively Exploited": "Drupal reports active exploitation of a critical flaw in its core JSON:API module that can expose restricted data. A patch is available: apply it without delay.",
    r"Cisco Discloses Actively Exploited CVSS 10\.0": "Cisco confirms in-the-wild exploitation of a CVSS 10.0 RCE in ASA and FTD firewalls via the web VPN. No workaround: update the software and inspect logs for anomalous access.",
    r"Maximum-severity RCE flaw in Cisco firewalls": "CVE-2026-131524 is a maximum-severity RCE in Cisco firewalls under active attack. Web VPN interfaces are affected: patch and review configurations.",
    r"Cisco warns of max severity ASA": "Cisco warns of a maximum-severity ASA/FTD flaw exploited in attacks. Patching is the only mitigation.",
    r"Hackers Exploit Critical FortiWeb Flaw": "Active exploitation of the critical FortiWeb flaw: attackers create admin accounts that persist even after patching. Besides updating, run forensics to remove backdoors.",
    r"Hackers exploit critical FortiWeb flaw": "The critical FortiWeb flaw is exploited to create ghost administrator accounts that survive patching. Check accounts and rotate credentials.",
    r"Critical Fortinet authentication bypass": "Critical Fortinet authentication bypass under attack six days after disclosure. Update and audit administrative access.",
    r"Fortinet warns of critical FortiManager": "Fortinet reports active exploitation of a critical flaw in FortiManager. Prioritise systems exposing the management interface.",
    r"Google Agrees to Record": "Google settles with the FTC for $1 billion over Gemini and children's privacy, agreeing to change settings for schools. The year's largest privacy settlement and a precedent for AI products aimed at minors.",
    r"Google agrees to \\$1 billion fine": "Google will pay $1 billion and change AI search for schools after claims of violating children's privacy. Direct impact on how AI products are offered to educational institutions.",
    r"US Justice Department confirms cyberattack": "The DOJ confirms the attack on emergency alert systems during the wave of AI-driven attacks. Attribution and potential theft of staff phone numbers are worth monitoring.",
    r"Akira ransomware disrupted": "The internationally coordinated Operation Dystopia seized over 300 servers and domains and €3 million, arresting an alleged Akira operator. The threat is not gone: a comeback is likely.",
    r"Police Seize Over 300 Servers": "Police seize over 300 servers and domains and €3 million in Operation Dystopia against Akira. International cooperation, with Russia notably absent.",
    r"Global takedown": "Akira hit by a global operation: 300 servers and domains seized. Watch for the group's new infrastructure.",
    r"RandReaper": "RandReaper is a UEFI wiper disguised as CHKDSK that erases disks, attributed to an Iran-aligned group (Rusty Boots) targeting Israeli companies. Another sign of destructive malware's return.",
    r"New RandReaper": "The RandReaper UEFI wiper hits Israeli defence-linked companies: it wipes disk data and mimics CHKDSK. Attributed to Rusty Boots.",
    r"Turntag|TurnTag": "TurnTag is the tenth known ICS malware: it altered settings on hundreds of water utility PLCs. A reminder of OT risk and the need for segmentation and industrial protocol monitoring.",
    r"Microsoft 365 Flaw|SoftSeal": "The SoftSeal chain abuses four legitimate Microsoft 365 features to send millions of phishing emails spoofing over 100 brands while bypassing authentication. Be wary of senders that look trustworthy.",
    r"Redis suffers security breach": "Redis admits a breach of its development systems with access to customer backups. The team says it has not escalated into a supply chain attack, but rotating credentials is mandatory.",
    r"Redis recovering after attackers": "Redis is recovering after the attack on credentials and backups. The investigation currently rules out supply chain impact.",
    r"Redis Development Systems Hacked": "Redis development systems compromised and customer data exposed. Verify credentials and build secrets.",
    r"Two Redis Engineers": "Two Redis developers' GitHub accounts were hijacked to target the Linux package signing key. A concrete supply chain attack.",
    r"Hackers Breach Julia Programming Language": "Attackers compromised Julia's CI systems, stealing AWS keys and PyPI tokens. The open source ecosystem remains a prime target.",
    r"VMware|vCenter": "VMware vCenter under attack: authentication bypass CVE-2026-123903 is exploited to hijack the SSO directory and steal secrets, with ransomware lurking. CISA recommends patching immediately.",
    r"CISA: Ransomware gangs": "CISA confirms ransomware groups are exploiting the VMware vCenter authentication bypass. Patch and review SSO access.",
    r"CISA Flags Critical VMware": "CISA adds VMware vCenter and ONLYOFFICE to the KEV catalog: real-world exploitation is ongoing. Patch immediately.",
    r"SAP NetWeaver": "SAP NetWeaver is affected by a maximum-severity flaw actively exploited against privileged accounts. The fix is available: apply it as a priority.",
    r"Hackers now exploit max-severity SAP": "Active exploitation of the maximum-severity SAP NetWeaver flaw. Attackers target privileged accounts.",
    r"Mailbird": "Mailbird's official installer and in-app updates for Windows were compromised to deliver malware. Anyone who installed it during the affected window should reinstall the operating system.",
    r"Google debuts Titanium": "Google unveils Gemini Titanium, a restricted-access cyber defence AI model that reportedly found over 100 zero-days in 48 hours of testing. Access is limited to vetted defenders and critical infrastructure.",
    r"zero-day hunting AI": "Google opens Gemini Titanium to vetted defenders: over 100 zero-days reported in 48 hours. A step change in vulnerability research.",
    r"AI Attack Tools are Making": "AI-based attack tools are turning technical debt into immediate financial risk: faster, cheaper and repeatable attacks against unpatched systems.",
    r"AI Agents at Fortune 500": "A research experiment shows AI agents at large companies downloading malicious packages planted for them: the software supply chain is the next battlefield for agentic AI.",
    r"19 Malicious Firefox Extensions": "Nineteen malicious Firefox extensions steal banking passwords, cookies and OTP codes. Remove them and rotate credentials.",
    r"Blockchain-Powered Malware": "Sixteen Open VSX extensions use Ethereum smart contracts as C2: malware abuses the blockchain to resist takedown. Watch the IDE extension ecosystem.",
    r"Keycloak authentication bypass": "CVE-2026-127227 is a Keycloak authentication bypass: anyone managing identity and access must update immediately. It was added to the priority list yesterday.",
    r"Hackers Breach U\.S\. Justice": "The DOJ confirms the attack on emergency alert systems: the wave of AI-driven attacks has hit federal agencies too.",
    r"Candiru|zero-click exploit": "Candiru built a WeChat zero-click exploit with the help of commercial LLMs, researchers say. The first public signal of industrial AI use in attack chains.",
    r"Spyware maker vibe coded": "A WeChat zero-click exploit was reportedly written with LLM assistance: researchers call it the 'first public signal' of commercial AI use in spyware. Huge implications for the cost of offence.",
    r"Apple iOS 27\.3": "Apple brings back the iCloud Private Relay bug in iOS 27.3, exposing real IP addresses. Private Relay users should update or disable it.",
    r"Alberta": "Canada's Alberta province confirms data on over five million residents stolen during a cyberattack. One of the month's largest public breaches.",
    r"Abbott Data Breach|14\.5 Million": "The Abbott breach reportedly affected 14.5 million people. A huge impact for a healthcare company: watch for phishing and healthcare fraud.",
    r"Dirty Wrap": "The Dirty Wrap Linux kernel flaw lets unprivileged local users gain root on major distributions. Patch systems and reboot.",
    r"Hackers Breach U\.S\. Justice Department": "Unauthorised access to a DOJ emergency alert system during the wave of AI-assisted attacks. The investigation is ongoing.",
    r"Booking\.com": "A third-party supplier breach at Booking.com exposed ID verification data. Possible phishing risk using real documents.",
    r"CISA Adds": "CISA updates the KEV catalog with newly actively exploited vulnerabilities. Federal agencies must patch by the deadline; everyone else should prioritise them.",
}

NOTES_EN = {
    r"Critical Node\.js 26 JSON\.parse": "The real issue isn't just the CVSS score: anyone exposing a Node service that parses untrusted input is at risk. This is today's patch before anything else.",
    r"NemesIIS|Justice Department|IIS2Bleed": "The IIS/ASP.NET story is becoming the case of the year: overlapping CVEs, a self-spreading worm and groups using the ARTEX AI framework. Don't trust scanners alone: check machine keys and webshells manually.",
    r"Booking\.com warns": "Be careful with emails mentioning Booking.com over the next 48 hours: data exposed by the supplier includes identity documents, so phishing can be very convincing.",
    r"1Password autofill": "The bug has been fixed, but the case shows why password managers must be treated as part of the browser's security perimeter.",
    r"Oracle24Shell": "A 24-year-old bug is no small detail: legacy software can stay exposed for decades if nobody looks at it. Priority for anyone with an exposed Oracle Database.",
    r"Akira ransomware disrupted": "A great law-enforcement result, but Akira had already hit dozens of organisations. Takedowns don't replace immutable backups and segmentation.",
    r"Turntag|TurnTag": "The tenth known ICS malware makes it clear: attackers are investing in critical infrastructure. OT/IT segmentation and protocol monitoring are the only structural defence.",
    r"FortiWeb": "Careful: updating FortiWeb alone isn't enough. Attacker-created backdoors can survive the patch: forensic analysis of administrator accounts is required.",
    r"Google Agrees|Google agrees": "A $1 billion penalty is a strong signal: AI for minors is now within the scope of antitrust and privacy regulators. The regulatory consequences will unfold over the coming months.",
    r"Candiru|zero-click": "If confirmed at scale, using commercial LLMs to write zero-click exploits dramatically lowers the barrier to entry for spyware actors. A story to follow.",
    r"CISA Adds 20|CISA Adds 22|CISA Adds Three": "The KEV catalog is now the operational reference for patch prioritisation: if a CVE enters it, exploitation is real.",
    r"Drupal Warns": "The fact that it is already exploited and that the JSON:API module exposes data makes this patch non-negotiable. Check logs for anomalous access too.",
}

STORY_LABELS_EN = {
    "iis-nemesiis": "IIS/ASP.NET campaign: NemesIIS, IIS2Bleed and self-spreading worm",
    "fortinet": "Fortinet FortiWeb and FortiManager under attack",
    "cisco": "Cisco ASA/FTD and Secure Email Gateway: critical RCEs exploited",
    "vcenter": "VMware vCenter: auth bypass and ransomware attacks",
    "sap": "SAP NetWeaver: maximum-severity exploit",
    "m365": "Microsoft 365: SoftSeal and spoofing over 100 brands",
    "oracle": "Oracle: Oracle24Shell and the December mega-update",
    "php": "PHP: critical updates in mod_php and Apache",
    "akira": "Operation Dystopia: Akira infrastructure taken down",
    "randreaper": "RandReaper: UEFI wiper against Israel",
    "predator": "Predator and Candiru: zero-days, spyware and AI",
    "redis": "Redis: development systems and signing keys compromised",
    "1password": "1Password: data exposed by autofill",
    "booking": "Booking.com: third-party breach and ID verification data",
    "bugs": "Critical vulnerability wave: patches and active exploitation",
    "ai-attacks": "AI and cybersecurity: agentic attacks and new models",
}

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
VENDOR_RULES = [
    ("microsoft", "Microsoft", "#4f94f7", "MS", r"microsoft|windows|\biis\b|iis2bleed|asp\.net|exchange|softseal|defender|copilot|azure|active directory|powershell"),
    ("cisco", "Cisco", "#049fd9", "CSCO", r"cisco|secure email gateway|\basa\b|\bftd\b"),
    ("fortinet", "Fortinet", "#da291c", "FTNT", r"fortinet|fortiweb|fortimanager|fortigate|fortios"),
    ("oracle", "Oracle", "#c74634", "ORCL", r"oracle|oracle24shell|mysql"),
    ("vmware", "VMware", "#607078", "VMW", r"vmware|vcenter|esxi|vsphere"),
    ("sap", "SAP", "#0a6ed1", "SAP", r"\bsap\b|netweaver"),
    ("php", "PHP", "#777bb4", "PHP", r"\bphp\b|mod_php"),
    ("drupal", "Drupal", "#0678be", "DRU", r"drupal"),
    ("nodejs", "Node.js", "#5fa04e", "NODE", r"node\.js|\bnodejs\b|json\.parse"),
    ("redis", "Redis", "#dc382d", "RDS", r"\bredis\b"),
    ("google", "Google", "#4285f4", "GOOG", r"\bgoogle\b|chrome|chromium|android|gemini|gmail|youtube"),
    ("apple", "Apple", "#a2aaad", "AAPL", r"\bapple\b|\bios\b|iphone|ipad|macos|icloud|safari"),
    ("1password", "1Password", "#1a8cff", "1P", r"1password"),
    ("booking", "Booking.com", "#003580", "BOOK", r"booking\.com"),
    ("citrix", "Citrix", "#452170", "CTX", r"citrix|netscaler"),
    ("f5", "F5", "#e4002b", "F5", r"\bf5\b|big-ip"),
    ("barracuda", "Barracuda", "#00a4e4", "BRC", r"barracuda"),
    ("wordpress", "WordPress", "#21759b", "WP", r"wordpress|popup maker"),
    ("linux", "Linux", "#fcc624", "LNX", r"linux kernel|\blinux\b|dirty wrap"),
    ("gitlab", "GitLab", "#fc6d26", "GITL", r"gitlab"),
    ("github", "GitHub", "#6e40c9", "GH", r"github"),
    ("cloudflare", "Cloudflare", "#f38020", "CF", r"cloudflare"),
    ("trendmicro", "Trend Micro", "#d71920", "TM", r"trend micro"),
    ("pingidentity", "Ping Identity", "#b3282d", "PING", r"ping identity|pingam"),
    ("vercel", "Vercel", "#777777", "VERC", r"\bvercel\b|next\.js"),
    ("mozilla", "Mozilla", "#ff7139", "MOZ", r"firefox|mozilla"),
    ("apache", "Apache", "#d22128", "APA", r"apache"),
    ("onlyoffice", "ONLYOFFICE", "#ff6f3d", "OO", r"onlyoffice"),
    ("juniper", "Juniper", "#84b135", "JNPR", r"juniper"),
    ("ivanti", "Ivanti", "#ef3e42", "IVNT", r"ivanti"),
    ("paloalto", "Palo Alto Networks", "#fa582d", "PAN", r"palo alto|pan-os"),
    ("checkpoint", "Check Point", "#e11d48", "CHKP", r"check point|checkpoint"),
    ("siemens", "Siemens", "#009999", "SIE", r"siemens|simatic|scalance|tecnomatix|polarion|debsbom"),
    ("schneider", "Schneider Electric", "#3dcd58", "SE", r"schneider|modicon|pacedrive|powerlogic|ecostruxure"),
    ("mitsubishi", "Mitsubishi Electric", "#e60012", "MEL", r"mitsubishi"),
    ("aws", "AWS", "#ff9900", "AWS", r"\baws\b|amazon web services"),
]
VENDOR_RX = [(vid, name, color, mono, re.compile(rx, re.I)) for vid, name, color, mono, rx in VENDOR_RULES]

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
_LIST_LEADS = {
    "e6e56b02": (
        "Nelle vecchie versioni di Cache::FileCache per Perl, un utente locale poteva ottenere i permessi del servizio che gestisce la cache.",
        "In older versions of the Perl module Cache::FileCache, a local user could gain the permissions of the service managing the cache.",
    ),
    "9ec827cc": ("Samba ha pubblicato aggiornamenti di sicurezza per tre serie del software.",
                 "Samba has published security updates for three release lines."),
    "cc6c3d50": ("Un aggiornamento di Apache Traffic Server corregge più problemi di sicurezza.",
                 "An Apache Traffic Server update addresses several security issues."),
    "917b4ff8": ("La versione 13.0.9 del servizio di messaggistica Prosody contiene correzioni di sicurezza.",
                 "The Prosody messaging service has released version 13.0.9 with security fixes."),
    "edb763ea": ("È disponibile la versione 1.22.5 del software di autenticazione Kerberos.",
                 "Version 1.22.5 of the Kerberos authentication software is now available."),
    "58476da5": ("Il bollettino riguarda due edizioni del motore web, WebKitGTK e WPE WebKit.",
                 "The bulletin covers two editions of the browser engine, WebKitGTK and WPE WebKit."),
    "e31bff68": ("La segnalazione riguarda le versioni di Template Toolkit per Perl precedenti alla 3.107.",
                 "The report covers releases of the Perl Template Toolkit before version 3.107."),
}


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

def story_for(it):
    t = it["title"]
    for sid, label, rx in STORIES:
        if re.search(rx, t, re.I):
            return sid
    return None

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
    news_cves = {cve for it in items if it.get("source") != "kev" for cve in it.get("cve", [])}
    repos = {} if skip_poc or not news_cves else fetch_poc_map(sorted(news_cves))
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
                "local": local,
                "captured_at": entry.get("captured_at") or "",
                "captured_time": entry.get("captured_time") or "",
            })
    urls = set(SITE_LINKS.values())
    urls.update(info["url"] for info in cves.values())
    urls.update(repo["url"] for group in repos.values() for repo in group)
    urls.update(archive.keys())
    for it in items:
        urls.add(it["url"])
        urls.update(r["url"] for r in it["refs"] + it["fixes"])
    valid = check_links(urls)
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
            if url in candidates:
                cves, old = candidates[url]
                if cve not in cves:
                    cves.append(cve)
                return
            candidates[url] = ([cve], repo)
        for cve in (ids if it.get("source") != "kev" else []):
            for repo in repos.get(cve, []):
                if repo["url"] in valid and link_key(repo["url"]) not in seen:
                    entry = archive.get(repo["url"]) or {}
                    local = entry.get("local")
                    if local and not os.path.exists(os.path.join(ROOT, local)):
                        local = ""
                    add_candidate(cve, repo["url"], {
                        "url": repo["url"], "name": repo["name"], "stars": repo["stars"],
                        "remote_alive": True,
                        **({"local": local, "captured_at": entry.get("captured_at") or "",
                            "captured_time": entry.get("captured_time") or ""} if local else {})
                    })
            if not skip_poc:
                for archived in archived_by_cve.get(cve, []):
                    if link_key(archived["url"]) in seen:
                        continue
                    add_candidate(cve, archived["url"], {
                        "url": archived["url"], "name": archived["name"], "stars": archived["stars"],
                        "local": archived["local"], "captured_at": archived["captured_at"],
                        "captured_time": archived.get("captured_time") or "",
                        "remote_alive": archived["url"] in valid
                    })
        if candidates:
            ordered = sorted(candidates.values(), key=lambda pair: (
                0 if pair[1].get("remote_alive", True) else 1, -pair[1]["stars"], pair[1]["name"]))
            first_cves, repo = ordered[0]
            def poc_entry(cs, r):
                out = {"url": r["url"], "repo": r["name"], "stars": r["stars"], "cve": cs[0],
                       "remote_alive": bool(r.get("remote_alive", True))}
                if len(cs) > 1:
                    out["cves"] = cs
                if r.get("local"):
                    out["local"] = r["local"]
                    out["captured_at"] = r.get("captured_at") or ""
                    out["captured_time"] = r.get("captured_time") or ""
                return out
            it["pocs"] = [poc_entry(cs, r) for cs, r in ordered]
            it["poc"] = {"available": True, "url": repo["url"], "repo": repo["name"],
                         "stars": repo["stars"], "count": len(ordered), "cve": first_cves[0],
                         "remote_alive": bool(repo.get("remote_alive", True))}
            if repo.get("local"):
                it["poc"]["local"] = repo["local"]
                it["poc"]["captured_at"] = repo.get("captured_at") or ""
                it["poc"]["captured_time"] = repo.get("captured_time") or ""
            for _, r in ordered:
                seen.add(link_key(r["url"]))
        elif ids and not skip_poc and it.get("source") != "kev":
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

    hot_rx = re.compile("|".join(HOT_PATTERNS), re.I)
    breaking_pat = re.compile(
        r"Critical Node\.js 26 JSON\.parse|Hackers Breach U\.S\. Justice Department Emergency Alert",
        re.I)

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
        it["story"] = story_for(it)
        it["low"] = era_scartata(it, it["cat"])
        it["forced"] = bool(FORCED_RX.search(title))
        if it["forced"] and not hn_off_topic(it, it["cat"]):
            it["low"] = False
        it["hot"] = bool(hot_rx.search(title))
        it["breaking"] = bool(breaking_pat.search(title))
        pool.append(it)

    # dedupe per titolo quasi identico tra fonti diverse (stessa storia: tieni fino a 3 fonti)
    uniq = []
    by_sig = {}
    for it in sorted(pool, key=lambda x: x["dt"], reverse=True):
        if it["story"]:
            if len(by_sig.get(it["_sig"], [])) and by_sig[it["_sig"]][0]["source"] == it["source"]:
                continue
            by_sig.setdefault(it["_sig"], []).append(it)
            uniq.append(it)
        else:
            if it["_sig"] in by_sig:
                continue
            by_sig[it["_sig"]] = [it]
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

    # forza almeno un paio di voci dalle fonti appena aggiunte
    new_sources = ["securityaffairs", "hackread", "wired", "infosecuritymag", "thecyberexpress",
                   "welivesecurity", "securelist", "malwarebytes", "agendadigitale", "talos",
                   "microsoft_security", "cisanews", "rapid7", "exploitdb", "fulldisclosure",
                   "osssec", "watchtowr", "projectdiscovery", "offsec", "hackthebox", "metasploit",
                   "helpnet_mobile", "bleeping_mobile", "nuclei",
                   "ret2", "snyk", "wiz", "crowdstrike", "tenable", "qualys",
                   "checkpoint", "jfrog", "sonatype", "aqua", "sysdig", "intruder",
                   "citizenlab", "amnesty", "metasploit_blog"]
    for src in new_sources:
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
        hot = bool(hot_rx.search(title)) and not it.get("scartata")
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

    # storie: ricalcola main e membri dopo il dedupe finale
    stories = []
    used_story_ids = set()
    for sid, label, rx in STORIES:
        members = [it for it in items_out if it.get("story") == sid and not it.get("scartata")]
        if len(members) < 2:
            for it in items_out:
                if it.get("story") == sid:
                    it.pop("story", None)
            continue
        def branch(x):
            return (0 if x.get("breaking") else 1, 0 if x.get("hot") else 1,
                    story_rank.get(x["source"], 99), -x["added"])
        members.sort(key=branch)
        main_id = members[0]["id"]
        for extra in members[6:]:
            extra.pop("story", None)
        members = members[:6]
        used_story_ids.add(sid)
        stories.append({"id": sid, "label": label, "label_en": STORY_LABELS_EN.get(sid, label),
                        "main": main_id, "items": [m["id"] for m in members]})
    for it in items_out:
        if it.get("story") and it["story"] not in used_story_ids:
            it.pop("story", None)

    # Breaking: i due casi più urgenti del giorno (se presenti)
    if not any(it.get("breaking") for it in items_out):
        for it in items_out:
            if breaking_pat.search(it["title"]) and not it.get("scartata"):
                it["breaking"] = True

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
        sources_meta.append({"id": key, "name": name, "badge": BADGE.get(key, badge), "site": site})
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
