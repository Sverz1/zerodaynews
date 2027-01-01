# Snapshot locale PoC · nysmb801/cs50-cybersecurity-final-project

- URL originale: https://github.com/nysmb801/cs50-cybersecurity-final-project
- Preso il: 2027-01-01
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# When Anybody Can Make Themselves Admin

### The Quantum CatDV Server zero-days, December 2026
**CS50's Introduction to Cybersecurity — Final Project**

[![Watch the presentation](https://img.youtube.com/vi/4EWOxUjHpSQ/hqdefault.jpg)](https://www.youtube.com/watch?v=4EWOxUjHpSQ)

▶️ **[Watch the presentation on YouTube](https://www.youtube.com/watch?v=4EWOxUjHpSQ)** (8:34)

- **Joshua Jordan** — Brooklyn, New York
- **edX username:** smb801
- **GitHub username:** nysmb801
- **Recording date:** December 30, 2026
- **Incident:** December 2026
- **CVEs:** CVE-2026-156441 and CVE-2026-156442

## What happened

CatDV Server is media asset management software used by broadcasters, studios, sports teams, and newsrooms to catalogue and share footage. In December 2026, Quantum confirmed that attackers exploited two zero-day flaws in a real customer environment running CatDV Server 10.8.0:

1. **CVE-2026-156441** (CVSS 9.1) — missing authentication for a critical function let a remote, unauthenticated attacker create a user account, including an administrator account, and log in with it.
2. **CVE-2026-156442** — a SQL injection flaw in reporting functionality that authenticated attackers could use to write files to the underlying server.

Chained together: create an admin account, sign in, then write files to the server. CISA added both CVEs to its Known Exploited Vulnerabilities catalog on December 23, 2026. The fix is CatDV Server 10.8.1 — but patching alone does not remove administrator accounts an attacker may already have created.

## Course topics

- **Securing Accounts** — missing authentication
- **Securing Software** — SQL injection
- **Securing Systems** — server file write
- **Securing Data** — media catalogue and asset exposure

## In this repo

- [`SCRIPT.md`](SCRIPT.md) — the full timed voiceover script
- [`SLIDES.md`](SLIDES.md) — slide-by-slide outline
- [`RESEARCH.md`](RESEARCH.md) — sourced research brief and timeline

## Key recommendations

- Patch to CatDV Server 10.8.1 or later
- Audit for rogue administrator accounts — the patch doesn't evict anybody
- Don't expose media asset management systems directly to the internet
- Least privilege, authentication on every critical function, parameterized queries
- Monitor account creation and reporting-function abuse; forensic triage if exploitation is suspected
