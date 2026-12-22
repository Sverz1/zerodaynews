# Snapshot locale PoC · Salehswt/Hunt-NemesIISBleedPass

- URL originale: https://github.com/Salehswt/Hunt-NemesIISBleedPass
- Preso il: 2026-12-22
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# Hunt-NemesIISBleedPass

PowerShell log hunter for the three IIS flaws fixed in December 2026. Point it at your logs and it shows who tried to exploit them and whether there are signs it worked.

| Name | CVE |
| --- | --- |
| NemesIIS (remote code execution) | CVE-2026-142748 |
| iis2bleed (memory leak) | CVE-2026-145705 |
| IIS Forms-auth bypass ("Pass") | CVE-2026-105519 |

![Demo](Hunt-NemesIISBleedPass-demo.gif)

## Run

```powershell
.\Hunt-NemesIISBleedPass.ps1 -Path D:\Logs
.\Hunt-NemesIISBleedPass.ps1 -Path D:\Logs -IocFile .\iocs.txt
```

Works on Windows PowerShell 5.1 and PowerShell 7. Run it with no arguments and it asks for the path. Full options: `Get-Help .\Hunt-NemesIISBleedPass.ps1 -Full`

## What it reads

Any text log, with no log type to declare: IIS, HTTPERR, WAF, proxy, firewall, CSV exports, JSON, syslog, `.gz`. Binary files such as `.evtx` are skipped, so export them to text or CSV first.

The script works on logs only, so it won't touch or scan the server itself. If you have a list of bad IPs or domains, pass it with `-IocFile`.

## Result

| Class | Meaning | Exit code |
| --- | --- | --- |
| `EXECUTED` | Signs the attack worked | 3 |
| `ATTEMPT` | Real exploit request, outcome unknown | 2 |
| `SUSPECT` | Needs a person to judge | 1 |
| `NOISE` | Usually scanners | 0 |

Every finding goes to a CSV in the current folder. Review it before sharing: it quotes raw log lines.

## Good to know

- HTTP status is not proof either way. A 200 does not confirm success and a 404 does not clear the host.
- Give it more than IIS logs. Newer exploit shells hide the command in a request header, so only WAF, proxy, Sysmon or EDR logs can show that it ran.
- Findings are leads, not proof. A clean result covers only the logs you supplied.

## Patches

Install all three from Microsoft: the 8 December .NET Framework update (NemesIIS), the 8 December Windows update (iis2bleed) and the 10 December out-of-band Windows update (auth bypass).

## Credits

I didn't come up with these detections on my own. The script is built on public research and detection work from the people below, so the credit goes to them.

- [Searchlight Cyber](https://www.slcyber.io/research/nemesiis-writeup), who found NemesIIS and published the write-up
- Pietro Foroni and the HWG Sababa and Equixly researchers, who found and documented iis2bleed ([iis2bleed.com](https://iis2bleed.com))
- [Microsoft](https://msrc.microsoft.com/update-guide/vulnerability/CVE-2026-142748) advisories and Azure WAF rules
- [Sophos X-Ops](https://sophos.com/en-us/blog/nemesiis-exploitation-targets-asp-net-machine-keys), [Huntress](https://huntress.com/blog/nemesiis-exploitation-iis-aspnet) and [CrowdStrike](https://www.crowdstrike.com/en-us/blog/crowdstrike-responds-to-exploitation-nemesiis/) for what attackers do after getting in
- [Lupovis](https://www.lupovis.io/blog/nemesiis-cve-2026-142748-credential-stealer-cloudflare-workers) and [LuemmelSec](https://x.com/theluemmel) for the header and fileless shell variants
- [Field Effect](https://fieldeffect.com/blog/mass-exploitation-nemesiis-cve-2026-142748), Arctic Wolf, TrustedSec, Spectrum Security, Acronis TRU, Censys and CERT-EU for request variants and hunting leads
- [BLuef0x27/nemesiis-detection-kit](https://github.com/BLuef0x27/nemesiis-detection-kit) and 4ndr3w6's Sigma and YARA rules
- [dinosn/CVE-2026-105519](https://github.com/dinosn/CVE-2026-105519) for the auth bypass proof of concept
