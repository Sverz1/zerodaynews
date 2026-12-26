# Snapshot locale PoC · sedat0kara/php2shell-defense-toolkit

- URL originale: https://github.com/sedat0kara/php2shell-defense-toolkit
- Preso il: 2026-12-26
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# PHP2Shell Defense Toolkit

Defensive audit, detection, hardening, and incident triage toolkit for **PHP2Shell** (`CVE-2026-109618` and `CVE-2026-109619`).

Built by **Sedat Kara** for authorized defensive analysis, configuration verification, and blue-team incident readiness.

> **Responsible Use:** All scripts and configurations in this repository are strictly defensive. Run checks only on systems and isolated lab environments you own or have explicit permission to assess.

## Patched PHP Version Thresholds

| PHP Branch | Vulnerable Below | Patched Minimum | Status |
| :--- | :--- | :--- | :--- |
| `8.5` | `< 8.5.12` | `8.5.12` | Supported |
| `8.4` | `< 8.4.27` | `8.4.27` | Supported |
| `8.3` | `< 8.3.36` | `8.3.36` | Supported |
| `8.2` | `< 8.2.35` | `8.2.35` | Supported |
| `<= 8.1` | All | None (EOL) | Upgrade to `8.2+` |

Always restart long-lived web workers (`php-fpm` / `apache2`) after upgrading PHP packages.

## Defense Flow

```mermaid
flowchart LR
    A["1. Version Audit"] --> B["2. Patch & Restart Workers"]
    B --> C["3. php.ini Hardening"]
    C --> D["4. Apache / WordPress WAF"]
    D --> E["5. 9-Point Audit (php_audit.php)"]
    E --> F["6. Log, YARA & IR Triage"]
```

## Repository Structure

```text
php2shell-defense-toolkit/
├── README.md
├── LICENSE
├── .gitignore
├── configs/
│   ├── php-hardening.ini
│   ├── php-emergency-mitigation.ini
│   ├── apache-waf.conf
│   └── wordpress-waf.conf
├── tools/
│   ├── php_audit.php
│   ├── log_detector.py
│   ├── version_checker.py
│   ├── incident_triage.py
│   ├── compliance_check.py
│   ├── wp_compat_check.py
│   ├── defense_matrix.py
│   └── collect_evidence.sh
├── samples/
│   ├── php_error_sample.log
│   ├── apache_access_sample.log
│   └── strace_shell_sample.log
├── tests/
│   └── run_all.py
└── docs/
    ├── technical-analysis.md
    ├── defense-playbook.md
    └── references.md
```

## Quick Start

All Python tools use only the Python standard library (zero external dependencies).

```bash
# Run the full verification suite
python tests/run_all.py

# Check PHP configuration (9 controls)
php tools/php_audit.php --docroot=/var/www/html

# Scan sample logs for PHP2Shell indicators
python tools/log_detector.py \
  --php-error samples/php_error_sample.log \
  --apache-log samples/apache_access_sample.log \
  --strace-log samples/strace_shell_sample.log

# Check a PHP version threshold or passive HTTP header
python tools/version_checker.py --selftest
python tools/version_checker.py --version 8.3.35

# Incident triage priority classifier
python tools/incident_triage.py --selftest
python tools/incident_triage.py --php-version 8.3.35 --yara-hit

# WordPress compatibility and defense layer coverage checks
python tools/wp_compat_check.py
python tools/defense_matrix.py
```

## Evidence Collection (Linux)

Before modifying a suspected host, preserve session files and logs in read-only fashion with SHA-256 checksums:

```bash
bash tools/collect_evidence.sh /tmp/php2shell_ir_bundle
```

## Documentation

- [Technical Analysis](docs/technical-analysis.md) - Root-cause breakdown, lab methodology, detection layers, and mitigation guidance.
- [Defense Playbook](docs/defense-playbook.md) - Concise 6-step checklist for system administrators.
- [References](docs/references.md) - Official PHP advisories, CVE entries, and standards.

## License

MIT License - see [LICENSE](LICENSE).
