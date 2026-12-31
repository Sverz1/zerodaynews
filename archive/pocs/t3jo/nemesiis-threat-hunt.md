# Snapshot locale PoC · t3jo/nemesiis-threat-hunt

- URL originale: https://github.com/t3jo/nemesiis-threat-hunt
- Preso il: 2026-12-31
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# NemesIIS threat hunt

Was your IIS server hit by NemesIIS (CVE-2026-142748)? `Invoke-NemesiisHunt.ps1` looks for traces and writes a report. It needs only PowerShell: no EDR, no SIEM, no installation. It reads and changes nothing, apart from writing its report.

**The guide:** [NemesIIS threat hunting with PowerShell](https://logbouncer.com/nemesiis-threat-hunting/) explains each check and what to do with the result.

## Get it
From the [releases](https://github.com/t3jo/nemesiis-threat-hunt/releases). Compare the SHA-256 with the one on the release page: `(Get-FileHash .\Invoke-NemesiisHunt.ps1).Hash`. The script isn't signed.

Tried on Windows Server 2012 R2, 2019, 2022 and 2025. It needs PowerShell 4 or later.

## Run it
In a 64-bit PowerShell with "Run as administrator". On a server that may be broken into, write to another drive, so that no deleted file is overwritten:
```powershell
powershell -ExecutionPolicy Bypass -File .\Invoke-NemesiisHunt.ps1 -OutputFolder D:\Hunt
```
Only copied logs, on another computer:
```powershell
powershell -ExecutionPolicy Bypass -File .\Invoke-NemesiisHunt.ps1 -LogsOnly -LogPath E:\copied-logs -OutputFolder D:\Hunt
```
`Get-Help .\Invoke-NemesiisHunt.ps1 -Full` lists all parameters.

## What it finds
| Level | Meaning |
|---|---|
| **Persistent** | Looks like a way back in: a web shell, or a task, service or account with a known name |
| **Executed** | The web server started a suspicious program, or its output lies on the disk |
| **Compiled** | ASP.NET compiled a page whose address holds attack code. Such code normally runs at once |
| **Attempt** | A request in the logs. Its status doesn't tell whether it worked |
| **Review** | New or unusual, often harmless. Somebody who knows the server has to look |

It also checks whether the December 2026 updates are installed, shows where the ASP.NET machine keys come from (never the keys), and marks requests that look like CVE-2026-105519 and CVE-2026-145705.

## What it can't do
- **"No trace found" is no proof.** The report lists what couldn't be read or was never recorded. Attacks inside the web server's process can leave nothing on the disk
- It knows names and patterns from published reports. Attackers change them
- IIS doesn't log request headers or POST bodies, so commands that were hidden there stay unknown

## Good to know
- **Antivirus programs may complain,** because the script holds the words it searches for. Read it before you run it
- **The report is confidential:** it holds addresses, file names and commands. `-HideAddresses` takes out the most important ones; look through it all the same
- The numbers at the end of the console output hold no names and no addresses

## Tests
`tests\Test-Hunt.ps1` builds a made-up server in a temporary folder. It needs no IIS and no administrator, and holds no working attack.

MIT license. By the author of [LogBouncer](https://logbouncer.com/), which watches IIS logs and the Windows Event Log and bans attackers in Windows Firewall.
