# Snapshot locale PoC · mattm225/IIS_Security_Check

- URL originale: https://github.com/mattm225/IIS_Security_Check
- Preso il: 2026-12-21
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# IIS Security Check: NemesIIS and IIS2Bleed Patch Status and IIS Log Scanner (PowerShell)

A single PowerShell script that checks Windows servers running Microsoft IIS for the December 2026 **NemesIIS (CVE-2026-142748)** and **IIS2Bleed (CVE-2026-145705)** fixes, and scans IIS logs, the Windows temp folder and other indicators for signs of compromise. It produces one HTML report with two tabs (**Patch status** and **Scanning**), plus CSV files for Excel. You are able to patch computers directly from the web app, reboot and refresh thier patch status.

![ISS Security Check WebApp](./3_WebApp_Screenshot.png)
*Figure 1: IIS Security Check WebApp.*

- **Patch status tab**: is IIS installed (running or not), and are the Windows cumulative update (IIS2Bleed, HTTP.sys) and the .NET Framework update (NemesIIS) installed? KB numbers link to the Microsoft Update Catalog, and an "Updates to install" table lists only the missing updates for each computer's OS and installed .NET Framework versions, in install order, with restart guidance. In the live report each computer has **Refresh**, **Install updates** and, when it needs a restart, **Restart** buttons, plus tick boxes for doing the same to several computers at once.
- **Scanning tab**: everything the scan found, in one place. The top summarizes **all servers**: one section each for the log scan, the temp files and the hunt findings, where every finding shows **how many servers have it and which ones** (click a name to jump to that server). Below, **each server has its own collapsed section** with summary chips (log matches, temp files, hunt findings); open it for the full detail. A **search box** finds the same text across servers: every word must match, put **`-`** in front of a word to exclude it (`php-cgi -where.exe` shows rows with php-cgi but not where.exe; `-ISWEB1` hides that computer), and use quotes for a phrase (`"end sub"`, `-"Program Files"`). Computers whose only remaining rows are excluded are hidden. The same rules work in each table's search box and in the filter box under every column heading (for example `-php` in the Subject filter). To search for text that starts with a minus sign, put it in quotes (`"-enc"`). Floating **Top / Expand all / Collapse all** buttons help with long pages. The scan covers:
  - **Log scan**: do the IIS logs contain suspicious request patterns? Hits with a 2xx response are highlighted. The default patterns include `end sub`, `end+sub` and `end%20sub` (IIS writes spaces in log fields as `+`), and `~1.con` (8.3 short-name probing). It also flags the NemesIIS indicator from public reporting (a **quote or newline character in the URL path**, raw, `%22`, `%27`, `%0A`, `%0D` or double-encoded), the IIS2Bleed signature (a 404 on a short name such as `WEB~1.CON` followed by a 206 from the same client), very long requests padded with one repeated character, and reads the HTTP.sys error logs (`HTTPERR`). By default it looks back to **December 2, 2026**, the day the flaw was reported (`-Days` changes this). **Client addresses:** IIS's `c-ip` is whatever connected to it, which behind a load balancer, reverse proxy or WAF is the proxy. If the log also has a forwarded-for column (`X-Forwarded-For`, `X-Real-IP`, `True-Client-IP`, `CF-Connecting-IP`), the real client is taken from it (the last non-private address, since clients can forge the start of the header) and the proxy is shown as **Via**; the IIS2Bleed correlation uses it too. If most addresses are private and no such column exists, the report says so and how to turn the logging on (IIS Manager, the site, Logging, Select Fields, Add Field, Source Type "Request Header", Source `X-Forwarded-For`).
  - **Temp files**: lists **only files created or modified within the `-Days` window** in `%SystemRoot%\Temp` (including sub-folders) on every computer with IIS that could be used to run code: programs and libraries (`.exe .dll .scr .msi` ...), script files (`.bat .cmd .ps1 .vbs .js .wsf .hta .py .pl .rb .sh` ...), web pages and server-side scripts (`.asp .aspx .ashx .asmx .ascx .asax .master .cshtml .vbhtml .php .jsp .cfm .htm .html .shtml` ...), and any file that starts with the `MZ` program header whatever its name. Files named like NemesIIS output (`o_xxxxxx.txt`, with or without the `NEMESIIS` marker) or tools seen in reported attacks (`zz.exe`, `main.exe`, `agent.exe` ...) are marked **Known attack artifact**. Each file shows its signature status and signer, company and version, SHA-256 and dates. Unsigned files and artifacts are listed first; web pages cannot be signed, so they always count as unsigned.
  - **Hunt**: other indicators from public NemesIIS / IIS2Bleed reporting, limited to activity on or after `-SinceDate` (default 2026-12-08): explicit `<machineKey>` elements (the IIS2Bleed target; key values are never read), HTTP/2 and HTTP/3 status, new or changed script files in the web roots (High if they contain command-execution code), programs started by `w3wp.exe` now and in the Security / Sysmon logs (`cmd.exe`, `whoami.exe` and other unexpected programs are High; `vbc.exe`, the compiler NemesIIS abuses, is Medium; normal children such as `php-cgi.exe`, `dotnet.exe` and `csc.exe` are Info and counted once), IIS workers that **started before the .NET update** (they may still run the old code until restarted), suspicious scheduled tasks, Defender exclusions, new accounts and group changes, unsigned or non-Microsoft IIS modules, application pools that run as LocalSystem or a domain account, dropped files under `C:\Users\Public` and `C:\ProgramData`, and **Exchange / SharePoint / WSUS / Remote Desktop Web Access / DotNetNuke** servers, which share the vulnerable code and should be patched first. Patching does **not** invalidate a stolen machine key: if a computer was exposed, rotate its machine keys and any secrets in its configuration. Security-log checks need an administrator account and process-creation auditing.
- **Sorting and filtering**: click any column heading in a report table to sort it (click again to reverse). Each table also has a box under every heading to filter that column, and a search box that searches all columns. All of these boxes accept several words (every word must match), `-word` to exclude rows containing a word, and `"quotes"` for phrases. On the Patch status tab the status tiles follow the filters, show "of N" next to each changed number, and a note says which filter they are based on, with a Clear filters link.

Keywords: IIS security, IIS log analysis, Windows Server patch compliance, CVE-2026-142748, CVE-2026-145705, NemesIIS, IIS2Bleed, HTTP.sys, .NET Framework, PowerShell, WinRM, incident response.

## Features

- Three modes: **Local**, **List** (named servers or a text file), **Domain** (every enabled Windows computer in Active Directory).
- Reads OS version/build, IIS version, W3SVC state, .NET Framework version and installed updates.
- Finds IIS log folders automatically (`applicationHost.config` plus `%SystemDrive%\inetpub\logs\LogFiles`) and scans recent log files. Only matching lines are returned over the network.
- Date/time-stamped output in `C:\Temp\IIS_Security_Scan`; earlier results are never overwritten.
- Exit codes for scheduled tasks and RMM tools (`-NoBrowser`).

## Requirements

- Windows PowerShell 5.1, started as administrator.
- Local administrator rights on every computer checked.
- List/Domain modes: PowerShell Remoting (WinRM, TCP 5985) enabled on the targets.
- Domain mode: the Active Directory PowerShell module (RSAT).

## Quick start
![ISS Security Check Run Menu](./1_PowerShell_RunMenu.png)
*Figure 1: IIS Security Check Run Menu.*
Run the script with no mode option (or press F5 in PowerShell ISE) and a menu asks how to run it: this computer, named servers, a server list file, all domain servers, or all domain computers. It then asks about log scanning, days of logs, and credentials. Typing `-Local`, `-ComputerName`, `-ComputerListFile` or `-Domain` skips the menu, as do `-NoMenu` and `-NoBrowser`.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

# Menu
.\IIS_Security_Check.ps1

# This computer
.\IIS_Security_Check.ps1 -Local

# Named servers, last 7 days of logs
.\IIS_Security_Check.ps1 -ComputerName WEB01,WEB02 -Days 7

# Servers from a file
.\IIS_Security_Check.ps1 -ComputerListFile C:\Temp\servers.txt

# Every Windows Server in the domain
.\IIS_Security_Check.ps1 -Domain -ServersOnly

# Unattended (scheduled task / RMM)
powershell.exe -ExecutionPolicy Bypass -File .\IIS_Security_Check.ps1 -Domain -ServersOnly -NoBrowser
```
![ISS Security Check PowerShell Results](./2_PowerShell_Results.png)
*Figure 1: IIS Security Check PowerShell Results.*
## Live report: Refresh, Install updates and Restart

After a scan the report opens as a web page served by the script on your own computer (`http://127.0.0.1:<port>/`, reachable only from this computer, and only with the secret link the script prints). While the script window stays open, the **Patch status** tab has:

- **Refresh** re-checks one computer: its patch status, `%SystemRoot%\Temp` files and Hunt findings (the Scanning tab is updated for that computer; the log scan results stay from the original scan). Computers that could not be checked have a **Retry** button.
- **Install updates** installs the missing KBs on one computer (.NET first, then the Windows cumulative update) and re-checks it. You confirm first.
- **Restart** appears for computers that need a restart (status RESTART REQUIRED, or a restart is pending). It restarts the computer after a **30 second warning** (`shutdown /a` on that computer cancels it), waits until the computer has really restarted and is reachable again (up to 20 minutes), and then checks its status. You confirm first, and the dialog warns that websites on it will be down. It is never offered for the computer that runs the script and is turned off by `-NoPatch`. A restart takes a production server out of service, so use it in your maintenance window.
- **Tick boxes** let you pick several computers (the heading box ticks every computer shown) and use **Refresh selected**, **Install updates on selected** or **Restart selected**. **Select computers needing updates** and **Select computers needing a restart** tick the right ones for you. Only ticked computers that are not hidden by a filter are used. `-MaxParallelActions` run at once and the rest wait in a queue.
- **Activity list** monitors every action live: Waiting, Working (with the current step, such as "KB5137287 downloading" or "restarting, waiting for it to come back"), Succeeded, Succeeded - restart needed, Check needed, or Failed with the reason. After each install or restart the computer is checked again automatically, and when everything has finished the page reloads with the new status. A computer counts as Succeeded only when it checks as OK afterwards, or its installs finished and it needs a restart.

**How Install updates gets the update onto a computer** (`-InstallMethod Catalog`, the default):

1. The script looks up each KB in the Microsoft Update Catalog and picks the entry that matches the target's **OS version and architecture** (x64, ARM64 or x86). For example, KB5137282 has separate entries for Windows 11 24H2, Windows 11 25H2 and Windows Server 2025.
2. It downloads the file once into the `Updates` folder under the output folder and reuses it for every computer that needs it. The download is checked against the catalog's digest and for a valid Microsoft signature. A file that fails is deleted.
3. It copies the file over PowerShell Remoting into a folder on the target that only SYSTEM and Administrators can use, and installs it with `wusa.exe` (`dism.exe` for `.cab` files) through a one-time scheduled task running as SYSTEM. The task and files are removed afterwards.

The target needs **no internet access and no WSUS approval**. If a KB cannot be downloaded, or does not apply to the computer, Windows Update on the target (or its WSUS server) is tried once. `-InstallMethod WindowsUpdate` reverses the order. Installing never restarts a computer by itself: use the **Restart** button (or restart it yourself) afterwards. If neither method can install a KB, the Activity list says why.

Stop the page with its **Stop server** button, Ctrl+C, or automatically after `-ServerIdleMinutes` (default 60) without activity. `-NoPatch` removes the Install updates and Restart buttons, and `-StaticReport` gives a plain report file with no web page. Unattended runs (`-NoBrowser`) never start the web page.

### Reopening a previous scan

Once the page has stopped you do not need to scan again. Every scan saves its data next to the report (`..._State.clixml`, with no credentials in it), and the live page can be started from it:

```powershell
.\IIS_Security_Check.ps1 -Resume                                   # the newest saved scan in the output folder
.\IIS_Security_Check.ps1 -ResumeFrom C:\Temp\IIS_Security_Scan     # newest scan in another folder
.\IIS_Security_Check.ps1 -ResumeFrom .\IIS_Security_Domain_20261210_1622.html   # a specific scan (or its _State.clixml)
```

The menu has the same thing: **6 Reopen a previous scan** lists the saved scans. The results on the page are as of the original scan until you use **Refresh** on a computer. If the scan used `-Credential` you are asked for it again (it is never saved). While you work, the scan data is kept up to date as actions finish, and the saved report and CSV files are rewritten when the page stops. Scans made before version 2.7.0 have no saved data and cannot be reopened. Treat the `_State.clixml` like the report: it contains your server names and findings.

## Output

| File | Contents |
|------|----------|
| `IIS_Security_<mode>_<date_time>.html` | Two-tab report (Patch status, Scanning) |
| `..._PatchStatus.csv` | Patch status, one row per computer |
| `..._LogHits.csv` | Every matching log line, parsed into fields |
| `..._LogServers.csv` | Log scan status per server |
| `..._TempFiles.csv` | New or modified programs, scripts and web pages found in `%SystemRoot%\Temp` |
| `..._Hunt.csv` | Hunt findings (severity, check, subject, detail) |
| `..._Unreachable.csv` | Computers that could not be checked, and why |
| `..._State.clixml` | The scan data, used by `-Resume` to reopen the live page (no credentials) |

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | All OK |
| 1 | VULNERABLE found |
| 2 | RESTART REQUIRED |
| 3 | REVIEW |
| 4 | Setup error |
| 5 | Some computers unreachable |
| 6 | Suspicious log matches found (takes priority over 1-5) |
| 7 | Unsigned or invalidly signed files (programs, scripts, web pages) found in `%SystemRoot%\Temp` (priority over 1-5, after 6) |
| 8 | High-severity Hunt findings (priority over 1-5, after 6 and 7) |

## Coverage of the Horizon3 NemesIIS recommendations

The script was reviewed against the [Horizon3 NemesIIS write-up](https://horizon3.ai/attack-research/attack-blogs/cve-2026-142748-nemesiis/) (December 9, 2026):

| Recommendation | In this script |
|----------------|----------------|
| Find every host where IIS serves classic ASP.NET, including Exchange, SharePoint and vendor products | IIS and the installed .NET Framework versions (3.5 to 4.8.1) are checked on every computer. Exchange, SharePoint, WSUS, Remote Desktop Web Access and DotNetNuke servers are flagged on the Hunt results as "Priority". Appliances and products that bundle their own IIS cannot be seen from outside. |
| Install the December .NET Framework update **and** the Windows cumulative update, then reboot | Both are checked per computer. **Install updates** installs them, **Restart** restarts the computer and re-checks it, and the Hunt flags IIS workers that started before the .NET update (they may still run the old code). |
| Isolate or retire Windows Server 2012 / 2012 R2 | Reported as VULNERABLE with no fix. Isolating or retiring them is up to you. |
| Contain what you cannot patch today (WAF, off the internet) | Not done by the script. See "Additional suggestions". |
| Search IIS and WAF logs back to December 2 for URLs with encoded quotes or newline characters | IIS logs are scanned back to December 2 by default, with a dedicated indicator for quote or newline characters in the URL path. WAF logs are not read. |
| Flag programs started by `w3wp.exe`, including `vbc.exe` | Running now and in the Security (4688) and Sysmon (1) logs. `vbc.exe` has its own Medium finding. `cmd.exe`, `whoami.exe` and other unexpected programs are High. |
| Text files named `o_` plus six characters in `C:\Windows\TEMP` | Flagged as known attack artifacts on the Temp files results. |
| Rotate machine keys and web.config secrets after patching | Explicit machine keys are reported (values are never read). Rotating is manual: see "Rotating machine keys". |
| Prioritize by impact (internet-facing, credentials and trust, internal apps, vendor products) | Partly: Exchange / SharePoint / WSUS / RD Web Access / DotNetNuke servers and application pools that run as LocalSystem or a domain account are flagged. Whether a server is reachable from the internet, and its path to Active Directory, are not determined. |
| Prove exploitability and test the fix | Not covered. The script never sends exploit traffic; use a testing tool such as NodeZero for that. |

## Limitations

This tool reports **indicators**. A clean report does not prove a server was not compromised.

- **Patch status** is read from installed updates and file/build versions. It cannot tell whether a server was already compromised before it was patched.
- **Logs** only help if IIS logging was on and the logs were kept. Attackers can delete logs. Only the fields IIS logs are available; request bodies are not.
- **Temp files and Hunt** only see what is still on disk. Memory-only implants, renamed tools, deleted files and anything an attacker hid outside the folders checked are not seen. Unsigned files are not always malicious, and signed files are not always safe.
- **Hunt events** (past `w3wp.exe` children, new accounts) need an administrator account, the Security log still holding the events, and process-creation auditing (event 4688 with command line) or Sysmon. Without these the Scanning tab says so or shows nothing for that check.
- **Machine keys**: the tool shows where an explicit `<machineKey>` exists but never reads the key, so it cannot tell whether a key was stolen.
- **Not covered:** outbound and cloud-metadata requests, WMI persistence beyond scheduled tasks, in-memory injection, cached `Temporary ASP.NET Files`, other web servers, and network-level activity. Use EDR or network tools for those.
- Checks are written for Windows PowerShell 5.1 and the public NemesIIS / IIS2Bleed reporting available on 2026-12-10. Indicator names and file names change; update the patterns as new reporting appears.
- Remote checks need PowerShell Remoting and administrator rights on each target. A computer that cannot be reached is listed, not checked.

## Additional suggestions

- **Patch first, then investigate.** Patching does not remove an existing web shell or invalidate a stolen key. If the Scanning tab shows anything suspicious, treat the server as possibly compromised: isolate it, keep copies of the logs and files, and rebuild or restore from a known-good state where you can.
- **Rotate machine keys** (see below) and other secrets that were readable by the web application (connection strings, API keys, service-account passwords, certificates and private keys on that server) **after** the server is clean.
- **Turn on logging that helps later:** process-creation auditing (event 4688 with command line), PowerShell script block logging, Sysmon, and keep IIS and HTTPERR logs off the web server's own disk (forward them to a log server).
- **Reduce exposure:** put a WAF or reverse proxy in front of public IIS, restrict management and admin interfaces by IP, and remove web-root write permission from application pool identities where the application does not need it.
- **Temporary mitigation if you cannot patch yet** (check the vendor advisory first): the IIS2Bleed attack needs HTTP/2 or HTTP/3, so disabling them (the Hunt results show which are on) removes that path until the update is installed. Test the effect on clients first.
- **Run this tool again** after patching and after any cleanup, and on a schedule (`-NoBrowser` with the exit codes above) so new files and findings appear as they happen.

## Rotating machine keys

An ASP.NET `<machineKey>` holds the keys that sign and encrypt ViewState, forms-authentication tickets, anti-forgery tokens and similar values. Anyone who has the key can forge those values and run code on the server. IIS2Bleed can leak a `web.config` that holds an explicit key, and patching does **not** change a key that has already been read, so a possibly exposed key must be replaced.

**Before you start**

1. Make sure the server is clean (web shells and other persistence removed). Otherwise the attacker can read the new key too.
2. Find every place a key is set. The Hunt results list each explicit `<machineKey>`: the server-level files (`%windir%\Microsoft.NET\Framework64\v4.0.30319\Config\web.config` and `machine.config`, plus the 32-bit `Framework` folder) and the `web.config` in each site or application. Keys set at a lower level override the server key.
3. Back up each `web.config`. Pick a quiet time.
4. For a **web farm or load-balanced site, every server must have the same key**. Generate one key set, apply it to all servers at once, and recycle them together, or users will bounce between servers that reject each other's cookies.
5. Do not rotate keys by hand for SharePoint, Exchange, Sitecore, Umbraco or other products that manage their own keys. Follow that product's procedure.

**Option A: IIS Manager**

1. Select the server, site or application, then open **Machine Key**.
2. Clear **Automatically generate at runtime** for the validation key and the decryption key, and clear **Generate a unique key for each application** if you want one shared key.
3. Set **Validation method** to `HMACSHA256` (or stronger) and **Encryption method** to `AES`.
4. Click **Generate Keys** in the Actions pane, then **Apply**. IIS writes the new keys to the `web.config` at that level and the application restarts.

**Option B: PowerShell** (run as administrator; generates random keys and writes them to one site, repeat per site or application)

```powershell
Import-Module WebAdministration
function New-HexKey([int]$Bytes) { $b = New-Object byte[] $Bytes; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b); ($b | ForEach-Object { $_.ToString('X2') }) -join '' }
$path = 'MACHINE/WEBROOT/APPHOST/Default Web Site'      # change to the site or site/application
Set-WebConfigurationProperty -PSPath $path -Filter 'system.web/machineKey' -Name validationKey -Value (New-HexKey 64)
Set-WebConfigurationProperty -PSPath $path -Filter 'system.web/machineKey' -Name decryptionKey -Value (New-HexKey 32)
Set-WebConfigurationProperty -PSPath $path -Filter 'system.web/machineKey' -Name validation   -Value 'HMACSHA256'
Set-WebConfigurationProperty -PSPath $path -Filter 'system.web/machineKey' -Name decryption   -Value 'AES'
```

For a web farm, generate the two key values once and set the same values on every server. Do not paste keys into tickets, chat or source control.

**Option C: remove the explicit key.** If the application does not need a fixed key (single server, no shared sessions across servers), delete the `<machineKey>` element or choose **Automatically generate at runtime**. Then there is no key in `web.config` for a file-read bug to leak. Applications in a web farm cannot do this.

**Optional hardening:** you can encrypt the `machineKey` section of `web.config` (`aspnet_regiis.exe -pef "system.web/machineKey" <site folder>` for a physical path) so the file no longer holds the key in plain text. Test it in a non-production copy first, and note that all servers in a farm need the same RSA key container.

**After rotating:** recycle the application pool (IIS does this for you when `web.config` changes), test sign-in and the main application pages, and run this tool again.

**What rotating changes (tell your users and application owners first)**

- **Users are signed out.** Forms-authentication tickets and ASP.NET Identity / OWIN cookies made with the old key stop working and users must sign in again.
- **Sessions and in-progress work can be lost** if the application keeps session or state in encrypted cookies or ViewState. A form that was open before the change can fail on submit with a "validation of viewstate MAC failed" or anti-forgery error until the page is reloaded.
- **Tokens in flight stop working:** password-reset and e-mail-confirmation links, "remember me" cookies, and anything else signed or encrypted with the old key.
- **Data the application encrypted with the machine key cannot be decrypted.** If code stores values protected with `MachineKey.Protect` or `MachineKey.Encode` (in a database, file or long-lived cookie), those values become unreadable after the key changes. Check with the application owner before rotating; in that case decrypt and re-encrypt with the new key, or keep the old key as a fallback in that application only while you migrate. Do not keep an exposed key as a fallback for long.
- **Web farms:** a mismatch between servers causes random failures and logouts until every server has the same key.
- **Config encrypted with RSA or DPAPI is not affected**, because `aspnet_regiis` protection does not use the machine key.
- **It does not clean up anything.** Rotation only stops forged tokens made with the old key. It does not remove a web shell, a new account, a scheduled task or any other persistence, and it does not change passwords or certificates.

## Version, authorship and license

- **Version:** 2.7.0 (2026-12-11). See the `.NOTES` section in the script for the change history.
- **Author:** Matt Moore. Developed with assistance from GitHub Copilot.
- **Copyright:** (c) 2026 Matt Moore
- **License:** [MIT](./LICENSE). Free to use, copy and modify, including commercially, as long as the copyright notice and attribution are kept.
- **Sources:** fixed builds and KB numbers come from public security advisories dated 2026-12-09; update links go to the [Microsoft Update Catalog](https://www.catalog.update.microsoft.com/).

## Notes

- Fixed builds and KB numbers are in the tables near the top of the script. Confirm them against the Microsoft Security Update Guide and update them if Microsoft revises its advisories.
- IIS log times are UTC and are shown as logged.
- Full help, including step-by-step PowerShell ISE instructions and troubleshooting: `Get-Help .\IIS_Security_Check.ps1 -Full`.
