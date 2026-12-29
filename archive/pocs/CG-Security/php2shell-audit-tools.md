# Snapshot locale PoC · CG-Security/php2shell-audit-tools

- URL originale: https://github.com/CG-Security/php2shell-audit-tools
- Preso il: 2026-12-29
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

![PowerShell](https://img.shields.io/badge/PowerShell-5.1+-blue.svg)
![Security Tool](https://img.shields.io/badge/Security-Audit%20Tool-red.svg)
![Maintained](https://img.shields.io/badge/Maintained-Yes-brightgreen.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

# PHP2Shell Audit Tools

This repository contains PowerShell scripts and documentation to help detect whether Windows hosts may be affected by PHP2Shell (CVE-2026-109618 and CVE-2026-109619), a pair of unauthenticated remote code execution vulnerabilities in PHP.

The goal is to answer two questions:

1. Does this machine have a vulnerable version of PHP installed?
2. If yes, are any known exploitation indicators present?

---

## Repository Structure

```text
scripts/
├─ Audit-PhpVersions.ps1
└─ Invoke-Php2ShellIOCScan.ps1

docs/
└─ incident-summary.md
```

---

## 1. Version Audit

Use this script to find PHP installations and check them against the fixed versions.

Run:

```powershell
.\scripts\Audit-PhpVersions.ps1
```

This script will:

- Look for PHP in PATH, running PHP and Apache processes, and common install folders (including XAMPP, WAMP and Laragon)
- Read each version from file metadata, without running PHP
- Mark each installation as VULNERABLE, OUTDATED, PATCHED or REVIEW
- Report whether `session.upload_progress.enabled` is on in the `php.ini` beside each installation

To search other folders as well, add `-RootPath 'D:\Apps','E:\Web'`.

| Branch | PHP2Shell fixed in | Follow-up RCE fixes in |
|---|---|---|
| 8.5 | 8.5.12 | 8.5.13 |
| 8.4 | 8.4.27 | 8.4.28 |
| 8.3 | 8.3.36 | 8.3.37 |
| 8.2 | 8.2.35 | 8.2.36 |
| 8.1 and older | No fixed release | No fixed release |

`OUTDATED` means PHP2Shell itself is fixed, but the November 2026 fixes for other remote code execution bugs, including CVE-2026-115560, are missing. Install the latest release of your branch rather than the minimum version shown here.

---

## 2. IOC Scan

Use this script to check a Windows web server for published indicators of compromise.

Run:

```powershell
.\scripts\Invoke-Php2ShellIOCScan.ps1
```

This script checks:

- Web server and PHP error logs for exploit tool markers and request-startup out-of-memory errors
- Web root folders for reported webshell file names
- PHP temp folders for session files used by exploit tooling, and for stray PHP files
- Whether PHP or Apache has started a shell or download tool that is still running
- Whether known botnet domains appear in the local DNS cache

The defaults are the standard IIS folders. For any other setup, pass your own paths:

```powershell
.\scripts\Invoke-Php2ShellIOCScan.ps1 `
    -WebRoot 'C:\xampp\htdocs' `
    -LogPath 'C:\xampp\apache\logs','C:\xampp\php\logs' `
    -TempPath 'C:\xampp\tmp'
```

**Reading the results:**

- `SUSPICIOUS`: an artifact on the host itself. Treat the machine as potentially compromised.
- `ATTEMPT`: exploit or scanner traffic in a log. This is not proof of compromise.
- `REVIEW`: can have an innocent cause. Look at it in context.
- `NOT CHECKED`: a location was missing, unreadable or compressed, so it was not covered.

---

## Limitations

- Exploit tools can change their markers, and web logs do not normally record request bodies. A clean scan does not prove a host is clean.
- Patching does not remove an attacker who is already present. Run the IOC scan on patched hosts too.
- These scripts target Windows. On Linux, use your distribution's security advisories: distributions backport fixes without changing the PHP version number, so comparing versions gives wrong results.

---

## Usage

Clone the repository:

```powershell
git clone https://github.com/CG-Security/php2shell-audit-tools.git
cd php2shell-audit-tools
```

Run the version audit:

```powershell
.\scripts\Audit-PhpVersions.ps1
```

Run the IOC scan:

```powershell
.\scripts\Invoke-Php2ShellIOCScan.ps1
```

Both tools are read-only. Run them as Administrator for best results.

---

## Additional Documentation

A high-level summary of PHP2Shell and how these tools support triage:

- [docs/incident-summary.md](docs/incident-summary.md)

---

## Disclaimer

These scripts:

- Do not alter any files
- Do not transmit data
- Are intended for triage and discovery only
- Should be used alongside SIEM searches, EDR results, and standard IR processes

Use these tools responsibly and verify findings against trusted threat intelligence sources.
