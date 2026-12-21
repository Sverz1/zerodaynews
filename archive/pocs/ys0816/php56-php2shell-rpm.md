# Snapshot locale PoC · ys0816/php56-php2shell-rpm

- URL originale: https://github.com/ys0816/php56-php2shell-rpm
- Preso il: 2026-12-21
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

# PHP 5.6.40 Security Backport RPM

## 1. Overview

This repository contains PHP 5.6.40 RPM packages rebuilt from Remi Collet's PHP 5.6 security backports for EL6, with additional security patches based on Anton Barinov's `php2shell-patches` project.

The packages address the following vulnerabilities:

- CVE-2026-109618
- CVE-2026-109619
- CVE-2026-115560
- CVE-2026-126714
- CVE-2026-128064
- CVE-2026-129289
- CVE-2026-129496
- CVE-2026-128988
- CVE-2026-150185
- CVE-2026-151070
- CVE-2026-150630
- CVE-2026-151113
- CVE-2026-150728
- CVE-2026-151083

## 2. Changes

- Based on Remi Collet's `PHP-5.6-security-backports` source code.
- Added Anton Barinov's `php-5.6-enhanced-remicollet.patch` as `Patch1` in the SPEC file. This patch is applied automatically during the `%prep` stage.
- Added individual security patches from Anton Barinov's `php2shell-patches` project:
  - `cve-2026-126714-php5.patch` (`Patch2`)
  - `cve-2026-128064-php5.patch` (`Patch3`)
  - `cve-2026-129289-php5.patch` (`Patch4`)
  - `cve-2026-129496-php5.patch` (`Patch5`)
  - `cve-2026-128988-php5.patch` (`Patch6`)
  - `cve-2026-151070-php56-73.patch` (`Patch7`)
  - `cve-2026-151113-150630-php5.patch` (`Patch8`)
  - `ghsa-8mvj-9vcm-2r68-php56-81.patch` (`Patch9`)
  - `ghsa-588p-2r25-9crr-php5.patch` (`Patch10`)
- Modified the SPEC file for EL6 compatibility.
- Preserved the original RPM Release number: `23.el6.remi`.

The original Release number was retained to maintain version dependencies with related packages such as `php-common` and `php-cli`.

## 3. RPM Information

| Item | Value |
|---|---|
| PHP Version | 5.6.40 |
| Target Environment | EL6 x86_64 |
| RPM Release | 23.el6.remi |
| Architecture | x86_64 |

## 4. Installation

If PHP `5.6.40-23.el6.remi` is already installed, use either of the following commands to reinstall the package using the RPM provided in this repository.

Using `yum`:

```bash
yum reinstall --disablerepo='*' php-5.6.40-23.el6.remi.x86_64.rpm
```

Or using `rpm`:

```bash
rpm -Uvh --replacepkgs php-5.6.40-23.el6.remi.x86_64.rpm
```

The `yum` command displays a transaction summary and prompts for confirmation before proceeding. Enter `y` to continue or `N` to cancel.

The `rpm` command performs the reinstall without an interactive confirmation prompt. To test the transaction without installing the package, run:

```bash
rpm -Uvh --replacepkgs --test php-5.6.40-23.el6.remi.x86_64.rpm
```

Run the installation command from the directory containing the RPM file.

## 5. Repository Structure

- `RPMS/x86_64/` - Built binary RPM packages
- `SOURCES/` - PHP source code, patches, and configuration files
- `SPECS/` - RPM SPEC file
- `SRPMS/` - Source RPM package
- `BUILD.md` - Build instructions
- `SHA256SUMS` - SHA-256 checksums of the included files

## 6. References

- Anton Barinov's PHP2Shell Patches  
  https://github.com/Anton-Barinov/php2shell-patches

- Remi Collet's PHP 5.6 Security Backports  
  https://github.com/remicollet/php-src-security/tree/PHP-5.6-security-backports

- Remi RPM Archive (EL6 PHP 5.6)  
  https://rpms.remirepo.net/archives/enterprise/6/php56/x86_64/

## 7. Disclaimer

This repository is intended for maintaining existing environments running PHP 5.6.40.

PHP 5.6 and RHEL/CentOS 6 are legacy versions. Additional security measures are required for the entire operating environment, including the operating system and PHP runtime.

The additional security patches documented in this repository specifically address the vulnerabilities listed above. They do not guarantee protection against other known or unknown vulnerabilities.

These patches are community-maintained backports and are not official PHP Group security releases.
