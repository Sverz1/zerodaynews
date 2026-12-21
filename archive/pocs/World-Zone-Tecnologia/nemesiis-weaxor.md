# Snapshot locale PoC · World-Zone-Tecnologia/nemesiis-weaxor

- URL originale: https://github.com/World-Zone-Tecnologia/nemesiis-weaxor
- Preso il: 2026-12-21
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# NemesIIS (CVE-2026-142748) e ransomware Weaxor

[English below](#english)

Paper, indicadores e regras de detecção da World Zone sobre a exploração em massa de servidores IIS pela CVE-2026-142748 (NemesIIS) em dezembro de 2026. O material vem da resposta a um incidente em que 85 origens externas atacaram os mesmos servidores, 16 delas executaram código e uma entregou o ransomware Weaxor, que criptografou um servidor 31 minutos depois da primeira execução.

Classificação: TLP:CLEAR.

## Conteúdo

| Caminho | Conteúdo |
|---|---|
| `paper/NemesIIS-Weaxor-paper-pt.pdf` | Paper em português: vulnerabilidade, cronologia, modus operandi por grupo, ATT&CK, indicadores, detecção e ações recomendadas |
| `paper/NemesIIS-Weaxor-paper-en.pdf` | Paper em inglês |
| `paper/attack-chain-*.png` | Cadeia de ataque do Weaxor e dos demais grupos |
| `iocs/iocs.csv` | Indicadores com tipo, papel, confiança, primeira e última observação (UTC) e contexto |
| `iocs/iocs.stix2.json` | Os mesmos indicadores em STIX 2.1 |
| `detection/yara/` | Regras YARA para o encryptor, arquivos criptografados, shell reverso, webshell, configuração do XMRig, backdoor Python e log do IIS |
| `detection/sigma/` | Regras Sigma para log do IIS, processos, eventos do Windows e correlações |
| `detection/suricata/` | Regras Suricata de entrada, resposta e saída |
| `detection/modsecurity/` | Regras SecLang para ModSecurity e Coraza |
| `detection/regex/` | Expressões regulares para caça em log do IIS e em caminhos de arquivo |

Os endereços no CSV e no STIX estão sem ofuscação, prontos para importação. Os IPs com papel `exploitation attempt` incluem scanners de pesquisa e têm confiança média. Bloqueie primeiro os de confiança alta.

## Uso das regras

As regras de HTTP só enxergam a requisição em claro: HTTP sem criptografia ou HTTPS decifrado em proxy reverso, WAF ou sensor com o certificado do servidor. As regras Suricata de entrada leem `http.uri.raw`, porque a URI da exploração quebra a normalização e o buffer `http.uri` sai vazio na maioria das requisições. As correlações Sigma exigem o mesmo valor de host no log do IIS (`s-computername`) e nos eventos do Windows (`Computer`).

No próprio IIS, o Request Filtering bloqueia o caminho da exploração enquanto a correção não é aplicada. O comando e o teste estão na seção 9 do paper.

## Validação

| Teste | Base | Resultado |
|---|---|---|
| Expressão de qualquer `/.../` | Todos os logs do IIS coletados no caso | Todas as requisições de exploração e de sonda detectadas, nenhum falso positivo |
| Suricata 7 | Requisições de exploração do caso remontadas em tráfego de rede, com e sem codificação | Todas as requisições com `/.../` detectadas, contagens de respostas 200 e 500 iguais às do log do IIS |
| Suricata 7 | 30 mil requisições legítimas dos mesmos servidores | Nenhum falso positivo |
| Suricata 7, pós-exploração | Tráfego sintético com os artefatos do caso | Cada regra disparou no tráfego correspondente |
| ModSecurity 3 | Requisições de exploração do caso | Todas bloqueadas |
| ModSecurity 3 | 8 mil requisições legítimas | Nenhum bloqueio de tráfego legítimo |
| YARA | Amostras do caso | As sete regras detectaram as amostras |
| YARA | 68 arquivos legítimos do caso e 60 mil arquivos de sistema | Nenhum falso positivo |
| Sigma | pySigma 2.4 com ATT&CK 20.1, compilação para Splunk | 14 regras válidas, 4 de correlação, sem aviso |
| STIX | stix2-validator | Pacote válido, sem aviso |

## Licença

O paper, as figuras e os indicadores (`paper/` e `iocs/`) seguem a [Creative Commons Attribution 4.0](LICENSE-CC-BY-4.0.txt). As regras de `detection/` seguem a [Detection Rule License 1.1](LICENSE-DRL-1.1.md). As duas permitem uso, adaptação e uso comercial com atribuição à World Zone.

---

## English

World Zone paper, indicators and detection rules on the mass exploitation of IIS servers through CVE-2026-142748 (NemesIIS) in December 2026. The material comes from an incident response in which 85 external sources attacked the same servers, 16 of them ran code and one delivered the Weaxor ransomware, which encrypted a server 31 minutes after the first execution.

Classification: TLP:CLEAR.

### Contents

| Path | Content |
|---|---|
| `paper/NemesIIS-Weaxor-paper-en.pdf` | Paper in English: vulnerability, timeline, modus operandi per group, ATT&CK, indicators, detection and recommended actions |
| `paper/NemesIIS-Weaxor-paper-pt.pdf` | Paper in Brazilian Portuguese |
| `paper/attack-chain-*.png` | Attack chain of Weaxor and the other groups |
| `iocs/iocs.csv` | Indicators with type, role, confidence, first and last seen (UTC) and context |
| `iocs/iocs.stix2.json` | The same indicators in STIX 2.1 |
| `detection/yara/` | YARA rules for the encryptor, encrypted files, reverse shell, webshell, XMRig config, Python backdoor and IIS log |
| `detection/sigma/` | Sigma rules for IIS logs, processes, Windows events and correlations |
| `detection/suricata/` | Suricata rules for inbound, response and outbound traffic |
| `detection/modsecurity/` | SecLang rules for ModSecurity and Coraza |
| `detection/regex/` | Regular expressions for hunting in IIS logs and file paths |

Addresses in the CSV and STIX files are not defanged, ready for import. IPs with the `exploitation attempt` role include research scanners and carry medium confidence. Block the high-confidence ones first.

### Using the rules

HTTP rules only see the request in clear text: unencrypted HTTP, or HTTPS decrypted at a reverse proxy, WAF or sensor holding the server certificate. Inbound Suricata rules read `http.uri.raw`, because the exploit URI breaks normalization and the `http.uri` buffer comes out empty for most requests. Sigma correlations need the same host value in the IIS log (`s-computername`) and in Windows events (`Computer`).

On IIS itself, Request Filtering blocks the exploitation path until the fix is applied. The command and the test are in section 9 of the paper.

### Validation

| Test | Data | Result |
|---|---|---|
| Any `/.../` expression | Every IIS log collected in the case | Every exploit and probe request detected, no false positives |
| Suricata 7 | Case exploit requests rebuilt as network traffic, with and without encoding | Every `/.../` request detected, 200 and 500 response counts matching the IIS log |
| Suricata 7 | 30 thousand legitimate requests to the same servers | No false positives |
| Suricata 7, post-exploitation | Synthetic traffic carrying the case artifacts | Each rule fired on its traffic |
| ModSecurity 3 | Case exploit requests | All blocked |
| ModSecurity 3 | 8 thousand legitimate requests | No legitimate traffic blocked |
| YARA | Case samples | All seven rules detected the samples |
| YARA | 68 legitimate case files and 60 thousand system files | No false positives |
| Sigma | pySigma 2.4 with ATT&CK 20.1, compiled for Splunk | 14 valid rules, 4 of them correlations, no warnings |
| STIX | stix2-validator | Valid bundle, no warnings |

### License

The paper, figures and indicators (`paper/` and `iocs/`) are licensed under [Creative Commons Attribution 4.0](LICENSE-CC-BY-4.0.txt). The rules in `detection/` are licensed under the [Detection Rule License 1.1](LICENSE-DRL-1.1.md). Both allow use, adaptation and commercial use with attribution to World Zone.
