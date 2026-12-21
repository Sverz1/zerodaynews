# Snapshot locale PoC · a1ohadance/nemesiis-scanner

- URL originale: https://github.com/a1ohadance/nemesiis-scanner
- Preso il: 2026-12-21
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# NemesIIS Scanner

Checks whether your IIS server is **vulnerable** to CVE-2026-142748 (NemesIIS pre-auth RCE, CVSS 9.8) and scans for **active compromise** indicators (webshells, suspicious process chains, IIS configuration anomalies).

Produces a self-contained HTML report with patch status, findings, remediation steps, and a pre-filled Cyber999 incident report email.

## Requirements

- Windows with IIS installed
- PowerShell 4.0 or later
- Run as Administrator (required for event log and IIS config access)
- No internet connection required (fully offline, read-only)

## Quick Start

1. Open **PowerShell as Administrator** (right-click PowerShell, select "Run as administrator")
2. Allow script execution for this session:

```powershell
Set-ExecutionPolicy Bypass -Scope Process
```

3. Add a temporary Defender exclusion (the script contains webshell detection patterns that AMSI flags as malicious):

```powershell
Add-MpPreference -ExclusionPath "C:\path\to\nemesiis-scanner"
```

4. Run the scan:

```powershell
.\Detect-NemesIISCompromise.ps1 -OutHtml report.html -OrgName "Your Organization"
```

5. Remove the Defender exclusion after the scan:

```powershell
Remove-MpPreference -ExclusionPath "C:\path\to\nemesiis-scanner"
```

Replace `C:\path\to\nemesiis-scanner` with the actual folder path.

The scan checks patch status first (are you vulnerable?), then scans for compromise indicators. Open `report.html` in a browser to see findings, remediation steps, and the Cyber999 reporting template.

**Optional**: save JSON output alongside the HTML, or scan extra web directories outside the default IIS webroots.

```powershell
.\Detect-NemesIISCompromise.ps1 -OutHtml report.html -OutFile report.json -OrgName "Your Organization"
.\Detect-NemesIISCompromise.ps1 -OutHtml report.html -ExtraWebRoot "D:\websites" -OrgName "Your Organization"
```

## Detection Modules

All checks are scoped to IIS/ASP.NET compromise indicators. No generic patterns that would flag normal desktop software.

| # | Module | What it checks |
|---|--------|---------------|
| 1 | Webshell Scanner | File content patterns, known hashes, suspicious filenames in IIS webroots |
| 2 | Process Chain Checker | Security 4688 and Sysmon 1 events for w3wp.exe spawning shells/LOLBins |
| 3 | Patch Status Check | System.Web.dll version against known fixed builds for CVE-2026-142748 |
| 4 | IIS Config Review | applicationHost.config security settings |
| 5 | IIS W3C Log Analysis | Webshell URI access, suspicious query strings, POST patterns in access logs |
| 6 | IIS Error Logs | HTTPERR and ASP.NET compile errors for runtime compilation indicators |
| 7 | IIS Module/Handler Audit | Non-standard native modules and ISAPI filters in applicationHost.config |
| 8 | IIS Registry Persistence | ISAPI filter registry entries, IFEO hijacks on w3wp/csc/aspnet binaries, services referencing web paths, ASP.NET TempDirectory tampering |
| 9 | Scheduled Task Audit | Tasks referencing inetpub/wwwroot/aspnet paths or w3wp.exe |
| 10 | IIS Network Connections | Outbound connections from w3wp.exe or iisexpress.exe (C2/exfiltration) |
| 11 | Recent Webroot Changes | Newly created/modified files with suspicious content in IIS site directories |
| 12 | ASP.NET Machine Key Check | Hardcoded/default machine keys that enable ViewState deserialization RCE |
| 13 | Windows Defender Check | Real-time protection status, signature currency, recent detections |

If IIS is not installed, the scanner returns CLEAN (the CVE only affects IIS servers).

## Exit Codes

| Code | Verdict | Meaning |
|------|---------|---------|
| 0 | CLEAN | No indicators found, system is patched (or IIS not installed) |
| 1 | COMPROMISE_DETECTED | HIGH-severity indicators present |
| 2 | UNPATCHED | IIS is installed but unpatched, no active compromise found |
| 3 | ERROR | Could not complete one or more checks |

## HTML Report Features

- Scan coverage grid showing which modules ran, skipped, or were unavailable
- Patch status with KB number and remediation commands
- Detailed findings with severity, matched patterns, and file paths
- Patch/remediation section with individual copy-paste commands
- Pre-filled Cyber999 incident report email template (auto-populated from scan results)
- Cyber999 and NACSA contact cards with phone, email, and online form links
- Three verdict states with distinct visual styling (green/clean, red/compromised, amber/unpatched)

## Reporting

If the scan returns COMPROMISE_DETECTED, the HTML report includes a pre-filled email template for Cyber999 incident response. Technical fields (hostname, findings, hashes, scan summary) are auto-populated from the scan. The reporter only needs to fill in:

- Their name, organization, position, phone, and email
- Source of attack IP (if known)
- Incident start date
- Actions already taken

Contacts:

- **Cyber999**: 1-300-88-2999 / cyber999@cybersecurity.my / +6019-266 5850
- **NACSA**: admin@nacsa.gov.my / +603-8064 4848
- **Online form**: https://www.mycert.org.my/portal/online-form

## Known False Positives

One documented known FP in the webshell scanner:

- `System.Diagnostics.Process.GetCurrentProcess()` in legitimate health-check handlers (e.g., .ashx files that report process uptime/memory). This triggers the ASPX-DIAGNOSTICS pattern. The scanner correctly flags it for human review at HIGH severity - the same API is used by real webshells.

## Sample Reports

### Compromise Detected

Server is unpatched and active compromise indicators were found (webshells, suspicious process chains, configuration anomalies).

![Compromise Detected](screenshot-compromise-full.png)

### Unpatched / Vulnerable

Server is unpatched and vulnerable to CVE-2026-142748, but no active compromise indicators were found yet.

![Unpatched Vulnerable](screenshot-unpatched-full.png)

### Clean (IIS Not Installed)

System does not have IIS installed. The CVE does not apply and no indicators were found.

![Clean](screenshot-clean-full.png)

## License

MIT

## Author

Fitri Sultan
