# Snapshot locale PoC · 0xahmetcan/nemesiis-wazuh-detection-lab

- URL originale: https://github.com/0xahmetcan/nemesiis-wazuh-detection-lab
- Preso il: 2026-12-21
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# NemesIIS (CVE-2026-142748) Tespit Laboratuvarı — Wazuh SIEM ile Detection Engineering

> **Özet:** VMware üzerinde izole bir ağda Kali Linux (saldırgan), Windows 11 + IIS (kurban) ve Ubuntu üzerinde Wazuh SIEM'den oluşan bir lab kurdum. Kurban makinenin IIS erişim loglarını ve Sysmon telemetrisini Wazuh'a aktardım ve Aralık 2026'da yayımlanan kritik **NemesIIS (CVE-2026-142748)** zafiyetinin sömürü izlerini yakalayan özel Wazuh kuralları yazdım.

![Lab genel görünüm](screenshots/00-cover.png)

---

## İçindekiler
1. [Proje Amacı](#1-proje-amacı)
2. [Zafiyet Hakkında](#2-zafiyet-hakkında)
3. [Lab Mimarisi](#3-lab-mimarisi)
4. [Kurulum Adımları](#4-kurulum-adımları)
5. [Log Toplama](#5-log-toplama)
6. [Tespit Kuralları](#6-tespit-kuralları)
7. [Test ve Doğrulama](#7-test-ve-doğrulama)
8. [Karşılaşılan Sorunlar ve Çözümleri](#8-karşılaşılan-sorunlar-ve-çözümleri)
9. [Öğrendiklerim](#9-öğrendiklerim)
10. [Kaynaklar](#10-kaynaklar)

---

## 1. Proje Amacı

- Gerçek ve güncel bir zafiyet için **uçtan uca bir tespit hattı** kurmak: log kaynağı → toplama → analiz → alert
- Halka açık tehdit istihbaratındaki (IoC/TTP) göstergeleri **çalışan SIEM kurallarına** dönüştürmek
- Kuralları **false positive / false negative** açısından test edip ince ayar yapmak
- SOC analisti bakış açısıyla alert'leri MITRE ATT&CK ile eşleştirmek

> ⚠️ **Etik not:** Bu proje tamamen savunma (blue team) odaklıdır. Lab internetten ve ev ağından izole edilmiştir. Repoda sömürü (exploit) kodu **bulunmaz**. Tespit kuralları, saldırının **log izlerini** taklit eden zararsız test istekleriyle doğrulanmıştır.

---

## 2. Zafiyet Hakkında

| Alan | Değer |
|---|---|
| CVE | CVE-2026-142748 |
| Takma ad | NemesIIS |
| CVSS | 9.8 (Critical) |
| Zayıflık | CWE-94 — Code Injection |
| Etkilenen | Klasik ASP.NET (.NET Framework / System.Web) + IIS |
| Etkilenmeyen | ASP.NET Core, .NET 5+ |
| Yama | 8 Aralık 2026 (Patch Tuesday) |
| Durum | Aktif olarak sömürülüyor, CISA KEV kataloğunda |

**Kısaca:** ASP.NET'in dinamik derleme hattında, istenen dosya yolunun derleme sırasında üretilen kaynak koda güvensiz şekilde eklenmesinden kaynaklanan bir kod enjeksiyonu zafiyeti. Kimlik doğrulama gerektirmeden, tek bir HTTP isteğiyle sunucuda kod çalıştırmaya imkân tanıyor.

### Tespit için kullanılan göstergeler (güvenlik araştırmacılarının yayımladığı)

**HTTP / IIS logu:**
- Üç veya daha fazla noktadan oluşan yol segmentleri (`/.../`)
- `WinSxS`, `aspnet_webadmin`, `default.aspx` rotalarının traversal ile birleşmesi
- URL-encoded Unicode tırnak ve satır ayırıcı karakterleri (`%E2%80%9C`, `%E2%80%9D`, `%EF%BC%82`, `%E2%80%A8`, `%E2%80%A9`)
- Cookieless oturum token'ları (`/(X(A))/`)
- User-Agent'sız istekler, alışılmadık uzunlukta yollar

**Süreç telemetrisi (Sysmon):**
- IIS worker süreci `w3wp.exe`'nin `vbc.exe`, `cmd.exe`, `powershell.exe`, `whoami.exe`, `certutil.exe` gibi alt süreçler başlatması

---

## 3. Lab Mimarisi

```mermaid
flowchart LR
    subgraph VMnet1["VMnet1 — Host-only lab ağı (192.168.50.0/24)"]
        K["🐉 Kali Linux<br/>Saldırgan / test trafiği<br/>192.168.50.10"]
        W["🪟 Windows 11 Pro<br/>IIS + ASP.NET 4.x<br/>Sysmon + Wazuh Agent<br/>192.168.50.131"]
        S["🛡️ Ubuntu 26.04 Server<br/>Wazuh Manager + Indexer + Dashboard<br/>192.168.50.30"]
    end
    K -- "HTTP test istekleri" --> W
    W -- "Loglar (1514/tcp)" --> S
    K -- "Dashboard (443/tcp)" --> S
```

| VM | İşletim Sistemi | Kaynaklar | Ağ Kartları | Rol |
|---|---|---|---|---|
| Kali | Kali Linux 2026.3 | 4 GB RAM | NAT + VMnet1 | Test trafiği, dashboard erişimi |
| wazuh-server | Ubuntu Server 26.04 LTS | 6 GB RAM, 4 vCPU, 60 GB | NAT + VMnet1 | SIEM |
| win-victim | Windows 11 Pro | 4 GB RAM, 2 vCPU, 64 GB | **Sadece VMnet1** | Kurban web sunucusu |

> Kurban makineye bilinçli olarak internet verilmedi: hem Windows Update'in zafiyeti yamalamasını önlemek hem de savunmasız bir makineyi dış dünyadan izole tutmak için. Gerekli dosyalar Kali üzerinden lab ağına aktarıldı.

![VMware Virtual Network Editor](screenshots/01-vmnet1.png)

---

## 4. Kurulum Adımları

### 4.1 Kali Linux — lab ağı için sabit IP

```bash
sudo nmcli con add type ethernet ifname eth1 con-name labnet \
  ipv4.method manual ipv4.addresses 192.168.50.10/24 \
  connection.autoconnect-priority 10
sudo nmcli con up labnet
ip -4 a show eth1
```

![Kali ip çıktısı](screenshots/02-kali-ip.png)

### 4.2 Wazuh Server (Ubuntu)

Kurulum sırasında ikinci ağ kartına (`ens34`) sabit IP verildi: `192.168.50.30/24`, gateway/DNS boş (internet NAT kartından).

![Ubuntu ip çıktısı](screenshots/03-ubuntu-ip.png)

Wazuh all-in-one kurulum (Wazuh 4.14):

```bash
sudo apt update && sudo apt upgrade -y
curl -sO https://packages.wazuh.com/4.14/wazuh-install.sh
sudo bash ./wazuh-install.sh -a -i   # -i: Ubuntu 26.04 henüz resmi destek listesinde olmadığı için sistem kontrolü atlandı
```

![Wazuh kurulumu başlıyor](screenshots/04a-wazuh-install-start.png)

![Wazuh kurulumu tamamlandı](screenshots/04b-wazuh-install-finished.png)

### 4.3 Windows 11 — kurban web sunucusu

IIS ve klasik ASP.NET 4.x (PowerShell, yönetici):

```powershell
Enable-WindowsOptionalFeature -Online -All -FeatureName `
  IIS-WebServerRole,IIS-WebServer,IIS-ASPNET45,IIS-NetFxExtensibility45, `
  IIS-ISAPIExtensions,IIS-ISAPIFilter,IIS-HttpLogging,IIS-ManagementConsole
```

![IIS karşılama sayfası](screenshots/05-iis-welcome.png)

### 4.4 Wazuh Agent (internetsiz kurulum)

Kurban makinede internet olmadığı için MSI paketi Kali'de indirilip basit bir HTTP sunucusuyla lab ağına sunuldu:

```bash
# Kali
mkdir -p ~/share && cd ~/share
wget https://packages.wazuh.com/4.x/windows/wazuh-agent-4.14.11-1.msi
python3 -m http.server 8000
```

![Kali'den dosya aktarımı](screenshots/06a-kali-file-transfer.png)

```powershell
# Windows (yönetici)
Invoke-WebRequest -Uri http://192.168.50.10:8000/wazuh-agent-4.14.11-1.msi -OutFile $env:tmp\wazuh-agent.msi
msiexec.exe /i $env:tmp\wazuh-agent.msi /q WAZUH_MANAGER='192.168.50.30' WAZUH_AGENT_NAME='win-victim'
NET START Wazuh
```

![Agent active](screenshots/06-agent-active.png)

### 4.5 Sysmon

Sysmon ve SwiftOnSecurity yapılandırması da aynı yöntemle Kali'den aktarıldı:

![Sysmon dosyalarının aktarımı](screenshots/07a-kali-file-transfer-sysmon.png)

Windows 11'in yerleşik (built-in) Sysmon özelliği, SwiftOnSecurity yapılandırmasıyla kullanıldı:

```powershell
Enable-WindowsOptionalFeature -Online -FeatureName Sysmon
sysmon -accepteula -i sysmonconfig.xml
Get-Service *sysmon*
```

![Sysmon running](screenshots/07-sysmon-running.png)

---

## 5. Log Toplama

Agent yapılandırmasına (`C:\Program Files (x86)\ossec-agent\ossec.conf`) iki kaynak eklendi:

```xml
<!-- IIS access logs -->
<localfile>
  <location>C:\inetpub\logs\LogFiles\W3SVC1\u_ex*.log</location>
  <log_format>iis</log_format>
</localfile>

<!-- Sysmon -->
<localfile>
  <location>Microsoft-Windows-Sysmon/Operational</location>
  <log_format>eventchannel</log_format>
</localfile>
```

Tam dosya: [`configs/ossec.conf`](configs/ossec.conf)

**Doğrulama:**

| Kaynak | Dashboard sorgusu | Sonuç |
|---|---|---|
| Sysmon | `data.win.system.channel: "Microsoft-Windows-Sysmon/Operational"` | ✅ Hazır kurallar (92031, 92205, 92066, 92021) tetiklendi |
| IIS | `location: *u_ex*` | ✅ 404 isteği → kural 31101 "Web server 400 error code" |

![Sysmon alertleri](screenshots/08-sysmon-events.png)

![IIS alerti](screenshots/09-iis-events.png)

> **SOC notu — false positive:** Sysmon'u kurar kurmaz gelen 92205 / 92066 / 92021 alertlerinin tamamı benim kendi kurulum işlemlerimden (PowerShell'in `C:\Windows`'a dosya kopyalaması, zip açması, geçici dosya silmesi) kaynaklandı. Kurallar teknik olarak doğru tetiklendi ama olaylar zararsızdı. Bağlamı okumak analistin işi.

---

## 6. Tespit Kuralları

Dosya: `/var/ossec/etc/rules/local_rules.xml` (Wazuh manager) — tam hali: [`rules/local_rules.xml`](rules/local_rules.xml)

```xml
<group name="nemesiis,web,attack,">

  <!-- IIS access log: NemesIIS URL signatures -->
  <rule id="100200" level="12">
    <if_group>web</if_group>
    <url type="pcre2">(?i)(\.{3,}[\\/]|winsxs|aspnet_webadmin|%E2%80%9[CD]|%EF%BC%82|%E2%80%A[89]|\(X\(A\)\))</url>
    <description>NemesIIS (CVE-2026-142748) possible exploitation attempt - suspicious IIS URL: $(url)</description>
    <mitre>
      <id>T1190</id>
    </mitre>
  </rule>

  <!-- Sysmon: IIS worker process spawned a suspicious child -->
  <rule id="100201" level="14">
    <if_group>sysmon_event1</if_group>
    <field name="win.eventdata.parentImage" type="pcre2">(?i)\\w3wp\.exe$</field>
    <field name="win.eventdata.image" type="pcre2">(?i)\\(vbc|cmd|powershell|whoami|hostname|ipconfig|certutil|net1?|reg|tasklist)\.exe$</field>
    <description>Possible NemesIIS post-exploitation: w3wp.exe spawned $(win.eventdata.image)</description>
    <mitre>
      <id>T1190</id>
      <id>T1059</id>
    </mitre>
  </rule>

</group>
```

### Kural mantığı

| Kural | Katman | Seviye | Ne yakalar | MITRE |
|---|---|---|---|---|
| 100200 | Ağ / web logu | 12 | Sömürü **denemesi** — URL'deki traversal, stok sayfa rotası ve encode edilmiş özel karakter imzaları | T1190 Exploit Public-Facing Application |
| 100201 | Uç nokta / süreç | 14 | Sömürü **başarısı** — IIS worker sürecinin derleyici veya komut yorumlayıcısı başlatması | T1190, T1059 Command and Scripting Interpreter |

**Neden iki katman?** 100200 "biri kapıyı zorluyor" der (yüksek hacim, deneme), 100201 "kapı açıldı ve içeride biri komut çalıştırıyor" der (düşük hacim, yüksek güven). Önceliklendirmede 100201 her zaman önce bakılacak alert'tir.

![local_rules.xml](screenshots/10-local-rules.png)

![Manager running](screenshots/11-manager-running.png)

---

## 7. Test ve Doğrulama

### 7.1 Kural 100200 — IIS imzası

Kali'den, imzayı taşıyan ama **hiçbir kod çalıştırmayan** zararsız bir istek gönderildi:

```bash
curl -s --path-as-is -A "" \
  "http://192.168.50.131/.../.../Windows/WinSxS/default.aspx" \
  -o /dev/null -w "%{http_code}\n"
```

Dashboard sorgusu: `rule.id: 100200` → ✅ **Tetiklendi (seviye 12)**

| Alan | Değer |
|---|---|
| `decoder.name` | `web-accesslog-iis-default` |
| `location` | `C:\inetpub\logs\LogFiles\W3SVC1\u_ex261216.log` |
| `data.srcip` | `192.168.50.10` (Kali) |
| `data.url` | `/.../.../Windows/WinSxS/default.aspx` |
| `data.id` (HTTP durum) | `404` |
| `data.user_agent` | `-` (User-Agent yok — ayrı bir gösterge) |
| `rule.mitre` | T1190 — Initial Access |

> HTTP 404 dönmesine rağmen alert üretildi. Bu bilinçli bir tercih: NemesIIS'te durum kodları sömürünün başarılı olup olmadığını güvenilir şekilde göstermediği için kural yanıt koduna bakmıyor.

![Rule 100200 alert](screenshots/12-rule-100200.png)

![Rule 100200 detay 1](screenshots/13a-rule-100200-detail.png)

![Rule 100200 detay 2](screenshots/13b-rule-100200-detail.png)

### 7.2 Kural 100201 — Süreç zinciri

Gerçek bir sömürü yapmadan "IIS worker sürecinin alt süreç başlatması" davranışını üretmek için kurban web köküne, dışarıdan girdi almayan ve **yalnızca sabit olarak `whoami.exe` çalıştıran** geçici bir test sayfası konuldu. Test bitince sayfa silindi.

```powershell
Set-Content -Path C:\inetpub\wwwroot\detection-test.aspx -Value '<%@ Page Language="C#" %><% System.Diagnostics.Process.Start("whoami.exe"); %>Detection test OK'
# test sonrası:
Remove-Item C:\inetpub\wwwroot\detection-test.aspx
```

```bash
curl http://192.168.50.131/detection-test.aspx
```

Dashboard sorgusu: `rule.id: 100201` → ✅ **Tetiklendi (seviye 14)**

| Alan | Değer |
|---|---|
| `decoder.name` | `windows_eventchannel` (Sysmon Event ID 1) |
| `data.win.eventdata.parentImage` | `C:\Windows\System32\inetsrv\w3wp.exe` |
| `data.win.eventdata.parentCommandLine` | `w3wp.exe -ap "DefaultAppPool" -v "v4.0" ...` |
| `data.win.eventdata.image` | `C:\Windows\System32\whoami.exe` |
| `data.win.eventdata.user` | `IIS APPPOOL\DefaultAppPool` |
| `data.win.eventdata.currentDirectory` | `c:\windows\system32\inetsrv\` |
| `rule.mitre` | T1190 + T1059 — Initial Access, Execution |

**Analist gözüyle bu olayda dikkat çekenler:**
- Üst süreç komut satırındaki `-v "v4.0"`, isteğin **klasik ASP.NET (.NET Framework 4.x)** hattında işlendiğini gösteriyor — NemesIIS'in etkilediği bileşen tam olarak bu.
- Süreci başlatan kullanıcı bir insan değil, uygulama havuzu kimliği (`IIS APPPOOL\DefaultAppPool`). Bir web sunucusu hesabının keşif aracı (`whoami`) çalıştırması normal iş akışında beklenmez.
- `whoami`, saldırganların kod çalıştırabildiklerini doğrulamak için ilk çalıştırdığı komutlardan biridir. Gerçek bir olayda bu alert'i, aynı kaynaktan gelen 100200 alertleriyle zaman çizelgesinde eşleştirmek gerekir.

![Rule 100201 — başlatılan süreç](screenshots/14a-rule-100201-process.png)

![Rule 100201 — üst süreç w3wp.exe](screenshots/14b-rule-100201-parent.png)

![Rule 100201 — IIS APPPOOL kullanıcısı](screenshots/14c-rule-100201-user.png)

![Rule 100201 — kural ve MITRE alanları](screenshots/14d-rule-100201-rule.png)

### 7.3 MITRE ATT&CK görünümü

![MITRE ATT&CK](screenshots/15-mitre.png)

> Panelde görünen diğer teknikler (Lateral Tool Transfer, Windows Service vb.) lab kurulumu sırasındaki yönetici işlemlerinden ve Wazuh sunucusunun kendi loglarından geliyor. NemesIIS kurallarının katkısı Initial Access (T1190) ve Execution (T1059) taktiklerinde.

---

## 8. Karşılaşılan Sorunlar ve Çözümleri

| Sorun | Sebep | Çözüm |
|---|---|---|
| Kali'de fare imleci görünmüyor | Hazır Kali imajı eski VMware donanım sürümüyle (Workstation 8.x) geliyor ve "Show all USB input devices" açık olduğu için oyuncu faresi VM'e doğrudan bağlanıyordu | VM'i güncel donanım sürümüne yükseltme + USB input passthrough'u kapatma |
| Windows 11 "EFI Network... Time out" | "Press any key to boot from CD" uyarısı kaçırıldı | VM reset + uyarı çıkınca tuşa basma |
| Windows 11 kurulumu internet istiyor | Kurban VM bilinçli olarak internetsiz | `Shift+F10` → `start ms-cxh:localonly` ile yerel hesap |
| Host ↔ VM kopyala-yapıştır çalışmıyor | VMware Tools kurulu değil | VM → Install VMware Tools |
| Sysinternals Sysmon kurulmuyor (`wevtutil im failed, exit 4201`) | Yeni Windows 11 build'lerinde ETW manifest kaydı hatası | Windows 11'in **yerleşik Sysmon** özelliğine geçiş (`Enable-WindowsOptionalFeature -FeatureName Sysmon`) |
| `wazuh-manager` başlamıyor: `Field 'url' is static` | Wazuh'ta `url`, `srcip`, `user` gibi alanlar statik; `<field name="url">` ile kullanılamaz | `<url type="pcre2">...</url>` etiketine geçiş |
| Dashboard saatleri yanlış | Panel tarayıcının (Kali) saat dilimini kullanıyor | `sudo timedatectl set-timezone Europe/Istanbul` |

![url statik alan düzeltmesi](screenshots/11a-url-static-fix.png)
*`<field name="url">` → `<url>` düzeltmesinden sonra manager'ın yeniden ayağa kalkması*

---

## 9. Öğrendiklerim

- **Tehdit istihbaratını kurala çevirmek:** Yayımlanan IoC listeleri ham haliyle kural değildir; hangi alanın hangi log kaynağında, hangi decoder ile, hangi isimle geldiğini bilmek gerekir.
- **Katmanlı tespit:** Web logu tek başına "deneme" ile "başarı"yı ayıramaz (HTTP 200/500 kodları güvenilir değil). Süreç telemetrisi bu boşluğu kapatır.
- **SIEM'in kendi kuralları:** Wazuh'un statik alanları gibi platforma özgü detaylar kuralın yüklenip yüklenmemesini belirler. Kural yazdıktan sonra manager'ın gerçekten ayağa kalktığını doğrulamak şart.
- **False positive'ler kaçınılmaz:** Yönetici işlemleri de "şüpheli" görünebilir; bağlam (kim, ne zaman, hangi değişiklik penceresinde) önemli.
- **Lab hijyeni:** Savunmasız makineyi izole ağda tutmak, internetsiz dosya transferi gibi gerçek dünyadaki kısıtlarla çalışmayı da öğretiyor.

- **Decoder'ı tanımak:** Wazuh'un IIS decoder'ı `data.srcport` alanına istemci portu yerine sunucu portunu (80) yazdı. Kural yazarken hangi alanın gerçekte neyi tuttuğunu alert detayından doğrulamak gerekiyor.

### Sonraki adımlar
- [x] 100200 kuralının uçtan uca testi
- [x] 100201 kuralının uçtan uca testi
- [ ] Meşru yönetim işlemleri için whitelist/istisna kuralları
- [ ] Aynı kaynaktan kısa sürede çok sayıda 100200 için frekans (correlation) kuralı
- [ ] Sigma formatında kural karşılıkları
- [ ] Active Response ile otomatik IP engelleme denemesi

---

## 10. Kaynaklar

- [Huntress — Exploitation of NemesIIS (CVE-2026-142748)](https://huntress.com/blog/nemesiis-exploitation-iis-aspnet)
- [TrustedSec — NemesIIS: Detection and Response](https://trustedsec.com/blog/nemesiis-detection-and-response)
- [Invicti — NemesIIS: Critical ASP.NET vulnerability](https://www.invicti.com/blog/web-security/nemesiis-cve-2026-142748-asp-net-rce-vulnerability)
- [Wazuh Documentation — Quickstart](https://documentation.wazuh.com/current/quickstart.html)
- [Microsoft Learn — Enable and configure Sysmon in Windows](https://learn.microsoft.com/en-us/windows/security/operating-system-security/sysmon/how-to-enable-sysmon)
- [SwiftOnSecurity — sysmon-config](https://github.com/SwiftOnSecurity/sysmon-config)

---

## Önerilen repo yapısı

```
nemesiis-wazuh-detection-lab/
├── README.md
├── configs/
│   └── ossec.conf
├── rules/
│   └── local_rules.xml
└── screenshots/
    ├── 00-cover.png
    ├── 01-vmnet1.png
    └── ...
```
