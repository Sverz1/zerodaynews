# Snapshot locale PoC · CG-Security/java4shell-audit-tools

- URL originale: https://github.com/CG-Security/java4shell-audit-tools
- Preso il: 2026-12-29
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

![PowerShell](https://img.shields.io/badge/PowerShell-5.1+-blue.svg)
![Security Tool](https://img.shields.io/badge/Security-Audit%20Tool-red.svg)
![Maintained](https://img.shields.io/badge/Maintained-Yes-brightgreen.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

# Java4Shell Audit Tools

This repository contains PowerShell scripts and documentation to help detect whether Windows hosts may be affected by Java4Shell (CVE-2026-114938), an unauthenticated remote code execution vulnerability in the Java runtime.

The goal is to answer three questions:

1. Does this machine have a vulnerable Java runtime, including ones bundled inside other applications?
2. Can this machine's CPU run the vulnerable code?
3. Are there any signs of attempted exploitation?

---

## Repository Structure

```text
scripts/
├─ Audit-JavaRuntimes.ps1
└─ Invoke-Java4ShellIOCScan.ps1

docs/
└─ incident-summary.md
```

---

## 1. Runtime Audit

Use this script to find Java runtimes and check them against the fixed versions.

Run:

```powershell
.\scripts\Audit-JavaRuntimes.ps1
```

This script will:

- Search Program Files, ProgramData, user folders, PATH, `JAVA_HOME` and running processes for `jvm.dll`, which also finds runtimes bundled with other software
- Read each version from the runtime's files, without running Java
- Mark each runtime as VULNERABLE, PATCHED, NOT AFFECTED or REVIEW
- Check whether the CPU supports AVX-512 VBMI, which the vulnerable code needs
- Report known workaround flags in environment variables and on running Java command lines

To search other folders as well, add `-RootPath 'D:\Apps','E:\Services'`.

| Java version | Affected | Fixed in |
|---|---|---|
| 27 | Before 27.0.1.1 | 27.0.1.1 |
| 25 | Before 25.0.5.1 | 25.0.5.1 |
| 21 | Before 21.0.13.1 | 21.0.13.1 |
| 17 | 17.0.6 to 17.0.21 | 17.0.21.1 |
| 18, 19, 20, 22, 23, 24, 26 | All releases | No fix. Move to a supported version |
| 8 Enterprise Performance Pack (Oracle) | Before 8u513-perf | 8u513-perf |
| 8 (standard), 11 and 16 | Not affected | |

These are the minimum versions. Install the latest update for your Java version.

**CPU check:** this needs PowerShell 7.4 or later. In Windows PowerShell 5.1 the script reports that the CPU could not be checked, and you should treat the host as exposed.

---

## 2. IOC Scan

Use this script to look for signs of exploitation.

Run:

```powershell
.\scripts\Invoke-Java4ShellIOCScan.ps1
```

No file hashes, domains or webshell names have been published for Java4Shell, so this script looks for side effects of the bug. It checks:

- JVM crash logs (`hs_err_pid*.log`) for memory crashes in the Base64 decoder
- Application logs for bursts of Base64 decoding errors
- Whether Java has started a shell or download tool that is still running

Java writes crash logs to the folder an application was started from. Add your application and log folders:

```powershell
.\scripts\Invoke-Java4ShellIOCScan.ps1 `
    -CrashPath 'D:\Apps' `
    -LogPath 'C:\Program Files\Apache Software Foundation\Tomcat 10.1\logs'
```

**Reading the results:**

- `SUSPICIOUS`: a crash that matches the bug. Treat it as a possible exploit attempt and investigate.
- `REVIEW`: can have an innocent cause. For example, build servers such as Jenkins start shells as part of normal work.
- `NOT CHECKED`: a location was missing, unreadable or compressed, so it was not covered.

Crash logs from fixed versions, or from CPUs without AVX-512 VBMI, are counted as not related.

---

## Limitations

- A successful exploit may not crash Java or leave a log entry. A clean scan does not prove a host is clean.
- Memory damage can cause a crash later, somewhere else. Such crashes are marked `REVIEW` because they do not mention Base64.
- Crash logs with a custom name (`-XX:ErrorFile`) are found only if the name starts with `hs_err`.
- Workaround flags stored in service settings, such as the Tomcat service manager, are not detected.
- Version checks cannot see a fix that a vendor added without changing the Java version number.
- These scripts target Windows. Containers and Linux hosts need their own checks.

---

## Usage

Clone the repository:

```powershell
git clone https://github.com/CG-Security/java4shell-audit-tools.git
cd java4shell-audit-tools
```

Run the runtime audit:

```powershell
.\scripts\Audit-JavaRuntimes.ps1
```

Run the IOC scan:

```powershell
.\scripts\Invoke-Java4ShellIOCScan.ps1
```

Both tools are read-only. Run them as Administrator for best results.

---

## Additional Documentation

A high-level summary of Java4Shell and how these tools support triage:

- [docs/incident-summary.md](docs/incident-summary.md)

---

## Disclaimer

These scripts:

- Do not alter any files
- Do not transmit data
- Are intended for triage and discovery only
- Should be used alongside SIEM searches, EDR results, and standard IR processes

Use these tools responsibly and verify findings against trusted threat intelligence sources.
