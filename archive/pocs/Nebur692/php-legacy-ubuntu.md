# Snapshot locale PoC · Nebur692/php-legacy-ubuntu

- URL originale: https://github.com/Nebur692/php-legacy-ubuntu
- Preso il: 2026-12-21
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

<div align="center">

# php-legacy-ubuntu

*Signed apt and dnf repositories with patched PHP 5.6–8.2 builds for Ubuntu 18.04 and 20.04 and CentOS 8*

[![Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/nebur69265723)
[![PayPal](https://img.shields.io/badge/PayPal-donate-00457C?logo=paypal&logoColor=white)](https://paypal.me/0SkillS)

🇬🇧 [English](#english) · 🇪🇸 [Español](#español)

</div>

---

## English

### ✨ What it is

The [Ondřej Surý PHP PPA](https://launchpad.net/~ondrej/+archive/ubuntu/php) no longer publishes packages
for Ubuntu 18.04 (bionic) or 20.04 (focal), but it still maintains the source of the old PHP branches for
newer releases. This repository holds **those exact sources rebuilt for bionic and focal**, so machines that
still run them can get the latest fixes, including **PHP2Shell (CVE-2026-109618 and CVE-2026-109619)**.

| Ubuntu | Branch | Version |
|---|---|---|
| 18.04 bionic | php7.1 | `7.1.33-85+ubuntu18.04.1+local2` |
| 18.04 bionic | php7.2 | `7.2.34-70+ubuntu18.04.1+local1` |
| 18.04 bionic | libgd3 | `2.2.5-4ubuntu0.5+local1` |
| 20.04 focal | php5.6 | `5.6.40-105+ubuntu20.04.1+local5` |
| 20.04 focal | php7.0 | `7.0.33-97+ubuntu20.04.1+local2` |
| 20.04 focal | php7.1 | `7.1.33-85+ubuntu20.04.1+local2` |
| 20.04 focal | php7.3 | `7.3.33-41+ubuntu20.04.1+local1` |
| 20.04 focal | php7.4 | `1:7.4.33-37+ubuntu20.04.1+local1` (replaces Ubuntu's own 7.4.3, see below) |
| 20.04 focal | php8.2 | `8.2.36-2+ubuntu20.04.1+local1` (with `php8.2-imagick` 3.8.1) |
| 20.04 focal | libgd3 | `2.2.5-5.2ubuntu2.4+local1` |

- The source is the PPA's: the `.dsc`, `.orig` and `.debian.tar.xz` files sit next to each build in
  `pool/<ubuntu>/<branch>/fuente/`. The `+local1` builds are the PPA's source unchanged, byte for byte.
- From `+local2` on, php5.6, php7.0 and php7.1 add the fixes the PPA ships for php7.2 and newer but not
  for these branches: CVE-2026-17543 (pgsql), CVE-2026-7260 (phar) and, for php5.6, CVE-2026-6722 (soap).
  The pgsql, phar and soap fixes for php5.6 are adapted to its engine. The extra patches are in `patches/`.
- **php7.3 and php7.4 (from `+local2` on)** keep one more patch on top of the PPA's source: the PHP2Shell fix empties PHP's object store before
  Xdebug 3.1 (the last release for PHP 7.x) releases the objects it keeps, so with Xdebug loaded every request that
  ended with `exit()` (Moodle's `redirect()`), a timeout or a destructor killed the PHP-FPM worker (SIGSEGV in
  `zend_objects_store_del`). The store is now emptied right after the extensions finish, before the memory is released.
- **`+local3`** (php5.6, php7.0, php7.1 and php7.3; on bionic, php7.1 and php7.2 `+local2`) adds the fixes of the
  2025-2026 PHP releases that the PPA's sources of these branches lack: the same 21-26 backports as the CentOS 8
  packages below (pgsql, phar, soap, openssl, mysqlnd, sockets, http, libxml, filters, ctype…), adapted to each branch.
  They are the `patches/<ubuntu>-<branch>/91NN-*.patch` files, applied after the PPA's own and the ones above.
- **PHP security release of 19 November 2026:** focal php7.0, php7.1, php7.3 and php7.4 and bionic php7.1 and php7.2 are built from
  the PPA's newest source, which carries it (and most of the backports below), plus only what that source still
  lacks, in `patches/<ubuntu>-<branch>/`: GH-11274, GH-22643, a mysqlnd statement leak, the bundled libgd fix (7.0/7.1),
  the Xdebug fix (7.3/7.4) and one missing mysqlnd length check (7.2). The new source also brings **CVE-2023-0662**
  (DoS through a multipart request with too many parts, `max_multipart_body_parts`), which the previous php7.0 and
  php7.1 builds here lacked. focal php5.6 (`+local4`) keeps its previous base and adds the release's fixes from the
  PPA's 5.6 backports (`92NN` patches). `session.upload_progress.enabled` is off by default now (CVE-2026-115560
  mitigation). php8.2 for focal is the PPA's 8.2.36 source rebuilt unchanged.
- **focal php5.6 `+local5`** adds five crash and leak fixes from the PPA's 5.6 backports: undefined
  behaviour in `round()`, a bailout in SOAP, a segfault in `Locale::filterMatches()` (#78804), `openssl_csr_get_subject()`/
  `openssl_csr_get_public_key()` leaking a CSR given as a string (ported by hand: the PPA's patch sits on its OpenSSL 3
  rework) and `getimagesize()` with `$imageinfo` returning false (#71848, which also closes **CVE-2025-14177**: a short
  read left uninitialised memory in `$imageinfo`), patches `9225`-`9229`. The PPA's php7.0 and
  php7.1 sources already carry them; **focal php7.0/php7.1 and bionic php7.1 `+local2`** only change the
  GHSA-mmf9-xm3v-hg2x test to take the fastest of three runs (`9110`), so it no longer fails now and then on a busy
  machine (php5.6: `9230`).
- **`libgd3`** is the system GD library: every `php*-gd` uses it (and so do other programs). It is
  Ubuntu's own package with Debian's fix for CVE-2026-9672 (GIF reader) added; `apt-get upgrade` installs it.
- Each branch folder also has its `SHA256SUMS` and the gzipped build log.
- The repository is **signed** with its own key. apt checks every index against it.
- **amd64 only.**

### 📦 Installation

Run as root (or put `sudo` in front) on every machine. **1. The key.** Download it and check the
fingerprint, which must be exactly `FD5D E92B 886F 8114 4ECB  14D2 85CC A24C 9890 D527`:

```bash
curl -fsSL https://raw.githubusercontent.com/Nebur692/php-legacy-ubuntu/main/php-legacy-ubuntu.gpg \
  -o /usr/share/keyrings/php-legacy-ubuntu.gpg
gpg --no-default-keyring --keyring /usr/share/keyrings/php-legacy-ubuntu.gpg --fingerprint
```

**2. The repository and its pin.** `$(lsb_release -cs)` picks `bionic` or `focal` on its own:

```bash
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/php-legacy-ubuntu.gpg] https://raw.githubusercontent.com/Nebur692/php-legacy-ubuntu/main $(lsb_release -cs) main" \
  > /etc/apt/sources.list.d/php-legacy-ubuntu.list
printf 'Package: php-common\nPin: release o=php-legacy-ubuntu\nPin-Priority: 99\n' \
  > /etc/apt/preferences.d/php-legacy-ubuntu
apt-get update
```

The pin makes sure this repository's `php-common` **never replaces one that is already installed** (it
declares `Breaks` against old PECL extensions such as `php-apcu` or `php-redis`).

**3. Ubuntu 18.04 only: `php-common`.** These builds need `php-common` 1:81 or newer, and stock bionic ships
1:60. Machines that used to have the Surý PPA already have it; this line only installs it when it is
missing or too old:

```bash
v=$(dpkg-query -W -f='${Version}' php-common 2>/dev/null); dpkg --compare-versions "${v:-0}" ge 1:81~ \
  || apt-get install php-common=2:101~+ubuntu22.04.1+deb.sury.org+1
```

Ubuntu 20.04 needs nothing extra: its stock `php-common` (2:75) is enough.

**4. Update.** First simulate it, then apply it:

```bash
apt-get -s upgrade | grep -E '^(Inst|Remv)'   # must not list any "Remv"
apt-get upgrade
systemctl restart 'php*-fpm' apache2 2>/dev/null; true
```

New installs work as usual, for example `apt-get install php8.2-fpm php8.2-mysql`.

> ⚠️ **Installing a new branch can change the whole machine** (it is how the PPA's packages work, and these are
> the same packages):
> - **`/usr/bin/php`:** every `phpX.Y-cli` (and `phpX.Y-fpm` brings it) registers itself in `update-alternatives`,
>   and the newest branch wins. Installing `php8.2-fpm` on a machine with PHP 7.4 turns `php` into 8.2 for cron
>   jobs, composer and every script. Pin it back afterwards:
>   `for b in php phar phar.phar; do update-alternatives --set $b /usr/bin/${b}7.4; done` (with your branch).
> - **Apache:** never install the bare `phpX.Y` package on a web server. It brings `libapache2-mod-phpX.Y`, and if
>   Apache was serving PHP with FPM it **switches Apache to the prefork MPM and enables mod_php for every site**
>   (tested: Apache did not come back up and no site answered). Install `phpX.Y-fpm` and the extensions you need by name, and check
>   first with `apt-get -s install …` that `libapache2-mod-php` is not in the list. If it already happened:
>   `a2dismod phpX.Y mpm_prefork && a2enmod mpm_event && systemctl restart apache2`.
> - The FPM of the new branch starts on its own but is **not** wired into Apache: `a2enconf phpX.Y-fpm` does it
>   for every site, or set its socket (`/run/php/phpX.Y-fpm.sock`) in each vhost.

### 🧭 Checking it

```bash
dpkg -l 'php*' 'libgd3' | awk '/^ii/ && /local[0-9]/ {print $2, $3}'
zgrep -c 'CVE-2026-109618' /usr/share/doc/php7.1-common/changelog.Debian.gz   # >= 1 (use your branch)
```

If PHP-FPM still runs the old binary, `ls -l /proc/$(systemctl show -p MainPID --value php7.1-fpm)/exe`
shows `(deleted)`: restart it.

### 🩹 Troubleshooting

- **Ubuntu 18.04 with Ubuntu's own PHP 7.2** (`7.2.24-0ubuntu0.18.04.x`): `apt-get upgrade` keeps it back
  because it needs the newer `php-common`. Installing it (step 3) **removes Ubuntu's `php-apcu` and
  `php-apcu-bc`**. Check it with `apt-get -s` first.
- **Ubuntu 20.04's own PHP 7.4** (`7.4.3-4ubuntu2.x`, no longer fixed without Ubuntu Pro) **is replaced by this
  repository's 7.4.33** on the next `apt-get upgrade`: the PPA's source, which already has every fix of the 7.4
  branch. Tested from a stock 20.04 with Apache (PHP-FPM and mod_php) and Ubuntu's own PECL extensions (xdebug,
  apcu, redis, igbinary, memcached, imagick, msgpack, memcache): nothing removed, every extension loads, and
  1300 requests with xdebug on gave no crash. Restart Apache and PHP-FPM afterwards (`systemctl restart`, not
  `reload`: Apache keeps the old `libphp7.4.so` loaded otherwise). To stay on Ubuntu's 7.4, pin it before upgrading:
  `printf 'Package: php7.4* libapache2-mod-php7.4 libphp7.4-embed\nPin: release o=php-legacy-ubuntu\nPin-Priority: 99\n' > /etc/apt/preferences.d/php-legacy-ubuntu-74`.
- **PECL extensions** (apcu, redis, xdebug…) already installed from the old PPA keep working: they are not
  replaced, and the PHP API of each branch does not change.
- `NO_PUBKEY` or `is not signed` in `apt-get update`: the key is missing or is not the one in
  `/usr/share/keyrings/php-legacy-ubuntu.gpg`. Repeat step 1.

### ⚙️ Maintaining the repository

- `tools/php-bionic.sh` and `tools/php-focal.sh` rebuild a branch on the target release
  (`prep` → `build` → `sim` → `install` → `export`). `prep` checks the PPA's signature and sha256 sums.
- **php5.6, php7.0 and php7.1:** after `prep`, copy `patches/<ubuntu>-<branch>/*.patch` into the source's
  `debian/patches/` and append their names to `debian/patches/series`; otherwise the build goes back to the
  PPA's source without the extra fixes. Drop a patch once the PPA ships that fix for the branch.
- Copy the exported folder to `pool/<bionic|focal>/<branch>/` and run
  `tools/publish-repo.sh <private-key.asc>`. It rebuilds `dists/` and signs it in a throwaway
  `ubuntu:24.04` container. Then commit and push.
- **Before relying on a rebuild**, push it and check it behaves like the previous commit:
  `tools/verify/run.sh ubuntu:20.04 php5.6 <previous-commit> main`. In throwaway Docker containers it installs
  both versions from this repository and compares the build fingerprint (modules, ini defaults, linked
  libraries), PHP's full test suite with real MariaDB and PostgreSQL, test by test, and a real website
  (phpMyAdmin under mod_php and PHP-FPM), page by page. It takes about 2 hours per branch. Only the tests of
  the fixes you added should change; rerun anything else with `tools/verify/repeat.sh` on both commits.
  With `PATCHES=patches/<ubuntu>-<branch>` the fixes' own tests run on both sides too (they should go from FAIL to
  PASS), and `REPO_RAW=http://<host>:<port>` reads the repository from a local web server instead of GitHub, so a
  rebuild can be checked before it is pushed.

### 🗑️ Removing it

```bash
rm /etc/apt/sources.list.d/php-legacy-ubuntu.list /etc/apt/preferences.d/php-legacy-ubuntu \
   /usr/share/keyrings/php-legacy-ubuntu.gpg && apt-get update
```

The installed packages stay as they are.

### 🎩 CentOS 8 (EL8)

The same idea for **CentOS 8.5** and other EL8 systems, on top of [Remi's](https://rpms.remirepo.net/)
packages. Remi no longer updates the old PHP branches for EL8; the packages here are Remi's own sources with
the missing fixes added, or Remi's latest builds unchanged where they already have every fix.

| Package | Version | What it is |
|---|---|---|
| `php73-php-*` (SCL, `/opt/remi/php73`) | `7.3.33-25.2.el8.legacy` | Remi's 7.3.33-25, which now has the 2025-2026 fixes this repository used to backport and the PHP release of 19 November 2026, plus GH-11274 (POST/PATCH kept on 307/308 redirects), GH-22643 (DatePeriod leak), the Xdebug 3.1 crash fix (see Ubuntu's php7.3/php7.4) and, from Ondřej Surý's backports, two crash fixes without a CVE: undefined behaviour in `round()` and a bailout in SOAP |
| `php72-php-*` (SCL) | `7.2.34-32.2.el8.legacy` | Remi's 7.2.34-32, which now has the 2025-2026 fixes and the PHP release of 19 November 2026, plus GH-11274 (POST/PATCH kept on 307/308 redirects), GH-22643 (DatePeriod leak), the missing check of a long scramble in mysqlnd's greeting and a statement reset leak (CVE-2025-1218), and the same two crash fixes as php73 (`round()`, SOAP bailout) |
| `php71-php-*`, `php70-php-*`, `php56-php-*` (SCL) | `7.1.33-34.3`, `7.0.33-47.3`, `5.6.40-47.3` (`.el8.legacy`) | Remi's last build of each branch (he no longer updates them) plus the backported fixes: the 2025-2026 ones as before, and now the PHP release of 19 November 2026 (from Ondřej Surý's backports of these branches) and GHSA-mmf9-xm3v-hg2x for the header folding our CVE-2025-1217 backport added; also five crash and leak fixes from his backports: undefined behaviour in `round()`, a bailout in SOAP, a segfault in `Locale::filterMatches()` (#78804), `openssl_csr_get_subject()`/`openssl_csr_get_public_key()` leaking a CSR given as a string, and `getimagesize()` with `$imageinfo` returning false (#71848; 7.1 already had it), which on 5.6 and 7.0 also closes **CVE-2025-14177** (a short read left uninitialised memory in `$imageinfo`) |
| `php74-php-*` (SCL) | `7.4.33-32.1.el8.legacy` | Remi's 7.4.33-32 (it already has every other fix, including the PHP release of 19 November 2026) plus the Xdebug 3.1 crash fix, built against ICU 78 like Remi's (`libicu78`) |
| `php82-php-*` (SCL) | `8.2.36-1.el8.remi` | Remi's build, unchanged |
| `php-*` from the `php:remi-7.2`, `php:remi-7.3`, `php:remi-7.4` **modules** (`/usr/bin/php`, `php-fpm`) | `7.2.34-32.2`, `7.3.33-25.2`, `7.4.33-32.1` (`.module_php.7.X.el8.legacy`) | the same sources and fixes as `php72`, `php73` and `php74` above, built as Remi's module packages |
| `gd3php` | `2.3.3-8.1.el8.legacy` | the GD library that every `php-gd` from Remi uses (SCL **and** the `php:remi-*` modules), with the fix for CVE-2026-9672 (GIF reader) |
| `libicu69`, `libicu74`, `libicu78`, `oniguruma5php`, `qdbm` | Remi's | libraries the branches above need |

- **PHP security release of 19 November 2026** (CVE-2026-129289, CVE-2026-115560, CVE-2026-126714, CVE-2026-129496,
  CVE-2026-129538 and seven more): every CentOS 8 branch here already has it (`php82`, `php74`, `php73`, `php72`, `php71`, `php70`, `php56`); so does every Ubuntu build here (see above). With it,
  `session.upload_progress.enabled` is **off by default** (the same mitigation Remi and Sury ship for CVE-2026-115560):
  set it to `On` in `php.ini` only if an application needs the upload progress.
- Every package is **signed** with the same key as the apt repository, and so is the metadata.
- The sources (`.src.rpm`) are in `el8/SRPMS/` and the build log is next to the packages, in `el8/x86_64/<branch>/`
  (`module-php-remi-7.X/` for the modules, whose source is `php-7.X…el8.legacy.src.rpm`).
- **Modules:** the repository publishes its own `php:remi-7.X` module document (`el8/modules.yaml`) that lists only the
  packages here. With the stream enabled, `dnf` sees them next to Remi's and installs the newer build; with the stream
  disabled, or with another one, it does not see them at all. The rest of the stream (`php-pecl-*`, `php-pear`…) is still Remi's.
- The `oci8` extensions are not here (they need Oracle's client). If Remi's `php73-php-oci8` (or the module's
  `php-oci8`) is installed, `dnf` cannot update that branch until it is removed.
- **Xdebug:** with Remi's own 7.3 and 7.4 builds (SCL and modules alike), Xdebug 3.1 kills the PHP-FPM worker when a
  request ends through `exit()`, a timeout, a fatal error or an exception. Every 7.3 and 7.4 package here carries the fix.

**What you need, depending on what the machine runs:**

| The machine runs… | Do this |
|---|---|
| PHP 7.2, 7.3 or 7.4 from the **module** (`php:remi-7.X`: `php-fpm`, `/etc/php.ini`) | Stay on the module. Add this repository and run `dnf upgrade 'php-*' gd3php`. **Do not install `php7X-php-*`** (see the warning below). |
| PHP 8.2 from the **module** (`php:remi-8.2`) | Stay on the module and run `dnf upgrade gd3php`: the module already has every PHP fix, and GD is the only thing it lacks. **Do not install `php82-php-*`**. |
| PHP 5.6, 7.0, 7.1, 7.2, 7.3 or 7.4 from Remi's **SCL** (`php56-php-*` … `php74-php-*`) | `dnf upgrade 'php56*' 'php7*' gd3php` |
| PHP 8.2 from Remi's **SCL** | `dnf upgrade gd3php` (the `php82` here is the same build as Remi's) |

**Before you start.** These packages are built and tested on **CentOS 8.5.2111**; they also work on CentOS Stream 8,
which is newer. Both live in `vault.centos.org` now (`mirrorlist.centos.org` no longer resolves). On 8.0–8.4, first
update to 8.5, `rpm` and `dnf` before the rest:

```bash
sed -i -e 's|^mirrorlist=|#mirrorlist=|' -e 's|^#baseurl=http://mirror.centos.org|baseurl=http://vault.centos.org|' /etc/yum.repos.d/CentOS-*
dnf upgrade --releasever=8.5.2111 rpm dnf && dnf upgrade --releasever=8.5.2111
```

Repeat the `sed` after any update that brings new `.repo` files with `mirrorlist=` back.

The packages of this repository verify with the rpm of CentOS 8.0–8.2 too (their signature header is 4 KB; the
`signature hdr data: BAD … out of range` error comes from CentOS Stream packages, not from these). Remi's
`remi-release` asks for EL 8.10, which CentOS 8 never reached: if it is installed, add `excludepkgs=remi-release`
to `/etc/dnf/dnf.conf` so `dnf upgrade` does not stop on it. This repository does not need Remi's.

**Installation** (as root). It needs **EPEL**, like Remi:

```bash
dnf install -y epel-release
curl -fsSL https://raw.githubusercontent.com/Nebur692/php-legacy-ubuntu/main/php-legacy-el8.repo \
  -o /etc/yum.repos.d/php-legacy-el8.repo
dnf upgrade gd3php 'php73*'     # what the table above says; it shows the key's fingerprint, accept it only if it is
                                # FD5D E92B 886F 8114 4ECB  14D2 85CC A24C 9890 D527
systemctl restart php73-php-fpm httpd 2>/dev/null; true
```

It can stay next to Remi's repository: the versions here are newer, so `dnf` takes them, and PECL extensions from
Remi (`php73-php-pecl-*`) keep working.

> ⚠️ **Installing `phpXX-php-fpm` changes Apache for every site.** Like Remi's own packages, it adds
> `/etc/httpd/conf.d/phpXX-php.conf`, which sends **every** `.php` to
> `/var/opt/remi/phpXX/run/php-fpm/www.sock` as soon as Apache reloads, and it does **not** start that service.
> On a machine that serves PHP from the module (`php.conf` → `/run/php-fpm/www.sock`) the sites answer 502/503.
> Either move to the SCL first (below) and only then reload Apache, or keep the module for every site: comment
> out the `<FilesMatch>` block of `phpXX-php.conf` and point each vhost that should use the SCL at its socket.

**A new SCL install** is not started for you: `systemctl enable --now php73-php-fpm`. Its commands are not in the
`PATH`: use the full path (`/opt/remi/php73/root/usr/sbin/php-fpm -t`), `scl enable php73 -- php-fpm -t`, or the
`php73` command for the CLI.

**Moving a site from the module to the SCL** (only if you really need the SCL branch):
- extensions: `diff <(php -m) <(php73 -m)` and install the missing `php73-php-<ext>`;
- `php.ini` and `php.d/`: copy your changes (`memory_limit`, `max_execution_time`, `upload_max_filesize`…) to
  `/etc/opt/remi/php73/php.ini` and `/etc/opt/remi/php73/php.d/`;
- the pool: `/etc/php-fpm.d/www.conf` → `/etc/opt/remi/php73/php-fpm.d/www.conf` (`user`, `group`, `listen`,
  `slowlog`, `php_admin_value[error_log]`, `php_value[session.save_path]`);
- `systemctl enable --now php73-php-fpm`, then `systemctl reload httpd`, then `systemctl disable --now php-fpm`;
- the sessions move to `/var/opt/remi/php73/lib/php/session`: logged-in users have to log in again.

**Checking it:** `rpm -q php73-php-common gd3php` (or `php56`/`php70`/`php71`/`php72`/`php74`) must end in `.el8.legacy` (`php82-*` ends in
`.el8.remi`: it is Remi's build, and that is right), and `rpm -q --changelog php73-php-common | head` lists the
added fixes.

**Maintaining it:** `tools/build-el8.sh <file.src.rpm> <scl> <out-dir>` rebuilds a branch in a throwaway CentOS 8.5
container, and `tools/verify/run-el8.sh <before-dir> <after-dir> <scl>` installs both builds on a clean CentOS 8.5
and compares them (fingerprint and PHP's full suite with MariaDB and PostgreSQL, test by test). Put the packages in
`el8/x86_64/<branch>/` (sources in `el8/SRPMS/`) and run `tools/publish-el8.sh <private-key.asc>`. It signs whatever
is not signed yet, checks every package against the published key and rebuilds and signs the metadata. Then
commit and push. For a module, build Remi's non-SCL source with `-` as the SCL and
`MOD=php:remi-7.X DIST=.module_php.7.X.el8.legacy`, with `IMG=` pointing at a CentOS 8.5 image that already has
`lmdb-devel` (its repositories do not ship it), compare with `run-el8.sh <before> <after> php:remi-7.X`, put the packages in
`el8/x86_64/module-php-remi-7.X/` and run `tools/modules-el8.sh` before `publish-el8.sh`.

**Removing it:** `rm /etc/yum.repos.d/php-legacy-el8.repo`. The installed packages stay as they are.

### 💙 Support

None of this would be possible without the community's support. If this project has been useful to you,
consider supporting it on [Ko-fi](https://ko-fi.com/nebur69265723) or [PayPal](https://paypal.me/0SkillS) —
every bit helps keep it maintained.

### ⚠️ Disclaimer

Unofficial rebuilds. Not affiliated with the PHP project, Ondřej Surý, Debian, Canonical, Remi Collet or Red Hat. All the packaging
work is Ondřej Surý's and the Debian PHP team's (Ubuntu) and Remi Collet's (CentOS); this repository only rebuilds it for older releases.
Use at your own risk.

---

## Español

### ✨ Qué es

El [PPA de PHP de Ondřej Surý](https://launchpad.net/~ondrej/+archive/ubuntu/php) ya no publica paquetes para
Ubuntu 18.04 (bionic) ni 20.04 (focal), pero sigue manteniendo el código de las ramas antiguas de PHP para
versiones más nuevas. Este repositorio tiene **ese mismo código recompilado para bionic y focal**, para que las
máquinas que todavía los usan reciban los últimos arreglos, entre ellos **PHP2Shell (CVE-2026-109618 y
CVE-2026-109619)**.

| Ubuntu | Rama | Versión |
|---|---|---|
| 18.04 bionic | php7.1 | `7.1.33-85+ubuntu18.04.1+local2` |
| 18.04 bionic | php7.2 | `7.2.34-70+ubuntu18.04.1+local1` |
| 18.04 bionic | libgd3 | `2.2.5-4ubuntu0.5+local1` |
| 20.04 focal | php5.6 | `5.6.40-105+ubuntu20.04.1+local5` |
| 20.04 focal | php7.0 | `7.0.33-97+ubuntu20.04.1+local2` |
| 20.04 focal | php7.1 | `7.1.33-85+ubuntu20.04.1+local2` |
| 20.04 focal | php7.3 | `7.3.33-41+ubuntu20.04.1+local1` |
| 20.04 focal | php7.4 | `1:7.4.33-37+ubuntu20.04.1+local1` (sustituye a la 7.4.3 del propio Ubuntu, ver abajo) |
| 20.04 focal | php8.2 | `8.2.36-2+ubuntu20.04.1+local1` (con `php8.2-imagick` 3.8.1) |
| 20.04 focal | libgd3 | `2.2.5-5.2ubuntu2.4+local1` |

- El código es el del PPA: los `.dsc`, `.orig` y `.debian.tar.xz` están junto a cada compilación en
  `pool/<ubuntu>/<rama>/fuente/`. Las compilaciones `+local1` son el código del PPA sin cambios, byte a byte.
- Desde la `+local2`, php5.6, php7.0 y php7.1 añaden los arreglos que el PPA publica para php7.2 y posteriores pero
  no para estas ramas: CVE-2026-17543 (pgsql), CVE-2026-7260 (phar) y, en php5.6, CVE-2026-6722 (soap). Los
  de pgsql, phar y soap de php5.6 están adaptados a su motor. Los parches añadidos están en `patches/`.
- **Las php7.3 y php7.4 (desde la `+local2`)** llevan un parche más sobre el código del PPA: el arreglo de PHP2Shell vacía la tabla de objetos
  de PHP antes de que Xdebug 3.1 (el último para PHP 7.x) suelte los objetos que guarda, así que con Xdebug cargado
  cada petición que acababa con `exit()` (el `redirect()` de Moodle), por tiempo o en un destructor tumbaba al
  trabajador de PHP-FPM (SIGSEGV en `zend_objects_store_del`). Ahora la tabla se vacía justo después de que terminen
  las extensiones, antes de liberar la memoria.
- **La `+local3`** (php5.6, php7.0, php7.1 y php7.3; en bionic, php7.1 y la `+local2` de php7.2) añade los arreglos
  de las versiones de PHP de 2025-2026 que le faltan al código del PPA de estas ramas: los mismos 21-26 arreglos
  portados que los paquetes de CentOS 8 de abajo (pgsql, phar, soap, openssl, mysqlnd, sockets, http, libxml,
  filtros, ctype…), adaptados a cada rama. Son los `patches/<ubuntu>-<rama>/91NN-*.patch`, que se aplican después
  de los del PPA y los de arriba.
- **Tanda de seguridad de PHP del 19 de noviembre de 2026:** las php7.0, php7.1, php7.3 y php7.4 de focal y las php7.1 y php7.2 de bionic salen
  del código más nuevo del PPA, que la trae (y casi todos los backports de abajo), más solo lo que a ese código aún le
  falta, en `patches/<ubuntu>-<rama>/`: GH-11274, GH-22643, una fuga de sentencias de mysqlnd, el arreglo de la libgd
  interna (7.0/7.1), el de Xdebug (7.3/7.4) y una comprobación de longitud de mysqlnd que faltaba (7.2). El código nuevo trae
  además **CVE-2023-0662** (DoS con una petición multipart de demasiadas partes, `max_multipart_body_parts`), que les
  faltaba a las php7.0 y php7.1 anteriores de aquí. La php5.6 de focal (`+local4`) conserva su base y añade los arreglos
  de la tanda desde los backports de 5.6 del PPA (parches `92NN`). `session.upload_progress.enabled` queda apagado por
  defecto (mitigación de CVE-2026-115560). La php8.2 de focal es el código 8.2.36 del PPA recompilado sin cambios.
- **La php5.6 de focal `+local5`** añade cinco arreglos de caídas y fugas de los backports del PPA para la 5.6:
  comportamiento indefinido en `round()`, una salida abrupta (bailout) en SOAP, un segfault en `Locale::filterMatches()`
  (#78804), la fuga de `openssl_csr_get_subject()`/`openssl_csr_get_public_key()` con un CSR dado como texto (portado
  a mano: el parche del PPA va sobre su reforma para OpenSSL 3) y `getimagesize()` con `$imageinfo` que devolvía false
  (#71848, que cierra además **CVE-2025-14177**: una lectura corta dejaba memoria sin inicializar en `$imageinfo`),
  parches `9225`-`9229`. El código del PPA de php7.0 y php7.1 ya los trae; **las php7.0/php7.1 de focal y la
  php7.1 de bionic `+local2`** solo cambian la prueba de GHSA-mmf9-xm3v-hg2x para que se quede con la más rápida de tres
  medidas (`9110`) y no falle de vez en cuando en una máquina cargada (php5.6: `9230`).
- **`libgd3`** es la librería GD del sistema: la usan todos los `php*-gd` (y otros programas). Es el paquete de
  Ubuntu con el arreglo de Debian para CVE-2026-9672 (lector GIF); `apt-get upgrade` la instala.
- Cada carpeta de rama lleva también su `SHA256SUMS` y el registro de compilación comprimido.
- El repositorio está **firmado** con una clave propia y apt comprueba con ella cada índice.
- **Solo amd64.**

### 📦 Instalación

Como root (o con `sudo` delante) en cada máquina. **1. La clave.** Se descarga y se comprueba la huella, que
tiene que ser exactamente `FD5D E92B 886F 8114 4ECB  14D2 85CC A24C 9890 D527`:

```bash
curl -fsSL https://raw.githubusercontent.com/Nebur692/php-legacy-ubuntu/main/php-legacy-ubuntu.gpg \
  -o /usr/share/keyrings/php-legacy-ubuntu.gpg
gpg --no-default-keyring --keyring /usr/share/keyrings/php-legacy-ubuntu.gpg --fingerprint
```

**2. El repositorio y su prioridad.** `$(lsb_release -cs)` elige solo `bionic` o `focal`:

```bash
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/php-legacy-ubuntu.gpg] https://raw.githubusercontent.com/Nebur692/php-legacy-ubuntu/main $(lsb_release -cs) main" \
  > /etc/apt/sources.list.d/php-legacy-ubuntu.list
printf 'Package: php-common\nPin: release o=php-legacy-ubuntu\nPin-Priority: 99\n' \
  > /etc/apt/preferences.d/php-legacy-ubuntu
apt-get update
```

La prioridad garantiza que el `php-common` de este repositorio **nunca sustituya a uno ya instalado** (declara
`Breaks` contra extensiones PECL antiguas como `php-apcu` o `php-redis`).

**3. Solo Ubuntu 18.04: `php-common`.** Estas compilaciones necesitan `php-common` 1:81 o posterior, y bionic
trae de serie la 1:60. Las máquinas que tuvieron el PPA de Surý ya lo tienen; esta línea solo lo instala si
falta o es antiguo:

```bash
v=$(dpkg-query -W -f='${Version}' php-common 2>/dev/null); dpkg --compare-versions "${v:-0}" ge 1:81~ \
  || apt-get install php-common=2:101~+ubuntu22.04.1+deb.sury.org+1
```

Ubuntu 20.04 no necesita nada más: su `php-common` de serie (2:75) ya vale.

**4. Actualizar.** Primero se simula y después se aplica:

```bash
apt-get -s upgrade | grep -E '^(Inst|Remv)'   # no debe salir ningún "Remv"
apt-get upgrade
systemctl restart 'php*-fpm' apache2 2>/dev/null; true
```

Las instalaciones nuevas funcionan como siempre, por ejemplo `apt-get install php8.2-fpm php8.2-mysql`.

> ⚠️ **Instalar una rama nueva puede cambiar toda la máquina** (así funcionan los paquetes del PPA, y estos son los
> mismos paquetes):
> - **`/usr/bin/php`:** cada `phpX.Y-cli` (y `phpX.Y-fpm` lo trae) se apunta en `update-alternatives`, y gana la
>   rama más nueva. Instalar `php8.2-fpm` en una máquina con PHP 7.4 hace que `php` pase a ser la 8.2 para el cron,
>   composer y todos los guiones. Después, déjalo fijo:
>   `for b in php phar phar.phar; do update-alternatives --set $b /usr/bin/${b}7.4; done` (con tu rama).
> - **Apache:** nunca instales el paquete `phpX.Y` a secas en un servidor web. Trae `libapache2-mod-phpX.Y` y, si
>   Apache servía PHP con FPM, **cambia Apache al MPM prefork y activa mod_php para todas las webs** (probado: Apache
>   no volvió a arrancar y ninguna web respondía). Instala `phpX.Y-fpm` y las extensiones que necesites por su nombre, y comprueba
>   antes con `apt-get -s install …` que no aparece `libapache2-mod-php`. Si ya ha pasado:
>   `a2dismod phpX.Y mpm_prefork && a2enmod mpm_event && systemctl restart apache2`.
> - El FPM de la rama nueva arranca solo, pero **no** se engancha a Apache: `a2enconf phpX.Y-fpm` lo hace para
>   todas las webs, o pon su socket (`/run/php/phpX.Y-fpm.sock`) en cada vhost.

### 🧭 Comprobarlo

```bash
dpkg -l 'php*' 'libgd3' | awk '/^ii/ && /local[0-9]/ {print $2, $3}'
zgrep -c 'CVE-2026-109618' /usr/share/doc/php7.1-common/changelog.Debian.gz   # >= 1 (con tu rama)
```

Si PHP-FPM sigue con el binario viejo, `ls -l /proc/$(systemctl show -p MainPID --value php7.1-fpm)/exe`
muestra `(deleted)`: reinícialo.

### 🩹 Problemas

- **Ubuntu 18.04 con el PHP 7.2 del propio Ubuntu** (`7.2.24-0ubuntu0.18.04.x`): `apt-get upgrade` lo retiene
  porque necesita el `php-common` nuevo. Instalarlo (paso 3) **desinstala `php-apcu` y `php-apcu-bc` de
  Ubuntu**. Compruébalo antes con `apt-get -s`.
- **El PHP 7.4 del propio Ubuntu 20.04** (`7.4.3-4ubuntu2.x`, sin arreglos si no se tiene Ubuntu Pro) **lo sustituye
  la 7.4.33 de este repositorio** en el siguiente `apt-get upgrade`: el código del PPA, que ya trae todos los arreglos
  de la rama 7.4. Probado desde un 20.04 de serie con Apache (PHP-FPM y mod_php) y las extensiones PECL del propio
  Ubuntu (xdebug, apcu, redis, igbinary, memcached, imagick, msgpack, memcache): no se quita nada, cargan todas y
  1300 peticiones con xdebug activo no dieron ningún fallo. Después, reinicia Apache y PHP-FPM (`systemctl restart`, no
  `reload`: si no, Apache sigue con la `libphp7.4.so` antigua cargada). Para quedarte con la 7.4 de Ubuntu, fíjala antes
  de actualizar:
  `printf 'Package: php7.4* libapache2-mod-php7.4 libphp7.4-embed\nPin: release o=php-legacy-ubuntu\nPin-Priority: 99\n' > /etc/apt/preferences.d/php-legacy-ubuntu-74`.
- **Las extensiones PECL** (apcu, redis, xdebug…) ya instaladas del PPA antiguo siguen funcionando: no se
  sustituyen y la API de PHP de cada rama no cambia.
- `NO_PUBKEY` o `is not signed` en `apt-get update`: falta la clave o no es la de
  `/usr/share/keyrings/php-legacy-ubuntu.gpg`. Repite el paso 1.

### ⚙️ Mantener el repositorio

- `tools/php-bionic.sh` y `tools/php-focal.sh` recompilan una rama en la versión de destino
  (`prep` → `build` → `sim` → `install` → `export`). `prep` comprueba la firma y los sha256 del PPA.
- **php5.6, php7.0 y php7.1:** después de `prep`, copia `patches/<ubuntu>-<rama>/*.patch` a `debian/patches/`
  del código y añade sus nombres al final de `debian/patches/series`; si no, la compilación vuelve al código del
  PPA sin los arreglos añadidos. Quita un parche cuando el PPA publique ese arreglo para la rama.
- La carpeta exportada se copia a `pool/<bionic|focal>/<rama>/` y se ejecuta
  `tools/publish-repo.sh <clave-privada.asc>`, que regenera `dists/` y lo firma en un contenedor
  `ubuntu:24.04` de usar y tirar. Después, commit y push.
- **Antes de fiarte de una recompilación**, súbela y comprueba que se comporta como el commit anterior:
  `tools/verify/run.sh ubuntu:20.04 php5.6 <commit-anterior> main`. En contenedores Docker de usar y tirar
  instala las dos versiones desde este repositorio y compara la huella de compilación (módulos, valores de
  ini, librerías enlazadas), la suite completa de PHP con MariaDB y PostgreSQL de verdad, prueba a prueba, y
  una web de verdad (phpMyAdmin con mod_php y con PHP-FPM), página a página. Tarda unas 2 horas por rama. Solo
  deben cambiar las pruebas de los arreglos que hayas añadido; lo demás, repítelo con `tools/verify/repeat.sh`
  en los dos commits. Con `PATCHES=patches/<ubuntu>-<rama>` también corren en los dos lados las pruebas de cada
  arreglo (deben pasar de FAIL a PASS), y `REPO_RAW=http://<equipo>:<puerto>` lee el repositorio de un servidor web
  local en vez de GitHub, para comprobar una recompilación antes de subirla.

### 🗑️ Quitarlo

```bash
rm /etc/apt/sources.list.d/php-legacy-ubuntu.list /etc/apt/preferences.d/php-legacy-ubuntu \
   /usr/share/keyrings/php-legacy-ubuntu.gpg && apt-get update
```

Los paquetes instalados se quedan como están.

### 🎩 CentOS 8 (EL8)

La misma idea para **CentOS 8.5** y otros sistemas EL8, sobre los paquetes de
[Remi](https://rpms.remirepo.net/). Remi ya no actualiza las ramas antiguas de PHP para EL8; los paquetes de
aquí son el mismo código de Remi con los arreglos que faltaban, o las últimas compilaciones de Remi sin tocar
cuando ya los tienen todos.

| Paquete | Versión | Qué es |
|---|---|---|
| `php73-php-*` (SCL, `/opt/remi/php73`) | `7.3.33-25.2.el8.legacy` | el 7.3.33-25 de Remi, que ya trae los arreglos de 2025-2026 que este repositorio portaba y la tanda de PHP del 19 de noviembre de 2026, con GH-11274 (POST/PATCH se conservan en las redirecciones 307/308), GH-22643 (fuga en DatePeriod), el arreglo de la caída con Xdebug 3.1 (ver las php7.3/php7.4 de Ubuntu) y, de los backports de Ondřej Surý, dos arreglos de caídas sin CVE: comportamiento indefinido en `round()` y una salida abrupta (bailout) en SOAP |
| `php72-php-*` (SCL) | `7.2.34-32.2.el8.legacy` | el 7.2.34-32 de Remi, que ya trae los arreglos de 2025-2026 y la tanda de PHP del 19 de noviembre de 2026, con GH-11274 (POST/PATCH se conservan en las redirecciones 307/308), GH-22643 (fuga en DatePeriod), la comprobación que faltaba de un scramble largo en el saludo de mysqlnd, una fuga al reiniciar sentencias (CVE-2025-1218) y los mismos dos arreglos de caídas que la php73 (`round()` y la salida abrupta de SOAP) |
| `php71-php-*`, `php70-php-*`, `php56-php-*` (SCL) | `7.1.33-34.3`, `7.0.33-47.3`, `5.6.40-47.3` (`.el8.legacy`) | la última compilación de Remi de cada rama (ya no las actualiza) con los arreglos portados: los de 2025-2026, como antes, y ahora la tanda de PHP del 19 de noviembre de 2026 (de los backports de Ondřej Surý para estas ramas) y GHSA-mmf9-xm3v-hg2x para el plegado de cabeceras que añadió nuestro backport de CVE-2025-1217; además, cinco arreglos de caídas y fugas de esos mismos backports: comportamiento indefinido en `round()`, una salida abrupta en SOAP, un segfault en `Locale::filterMatches()` (#78804), la fuga de `openssl_csr_get_subject()`/`openssl_csr_get_public_key()` con un CSR dado como texto y `getimagesize()` con `$imageinfo` que devolvía false (#71848; la 7.1 ya lo tenía), que en la 5.6 y la 7.0 cierra además **CVE-2025-14177** (una lectura corta dejaba memoria sin inicializar en `$imageinfo`) |
| `php74-php-*` (SCL) | `7.4.33-32.1.el8.legacy` | el 7.4.33-32 de Remi (que ya trae todos los demás arreglos, también los de la tanda del 19 de noviembre de 2026) con el de la caída con Xdebug 3.1, enlazado con ICU 78 como el de Remi (`libicu78`) |
| `php82-php-*` (SCL) | `8.2.36-1.el8.remi` | la compilación de Remi, sin tocar |
| `php-*` de los **módulos** `php:remi-7.2`, `php:remi-7.3`, `php:remi-7.4` (`/usr/bin/php`, `php-fpm`) | `7.2.34-32.2`, `7.3.33-25.2`, `7.4.33-32.1` (`.module_php.7.X.el8.legacy`) | el mismo código y los mismos arreglos que `php72`, `php73` y `php74` de arriba, compilados como los paquetes del módulo de Remi |
| `gd3php` | `2.3.3-8.1.el8.legacy` | la librería GD que usan todos los `php-gd` de Remi (los SCL **y** los módulos `php:remi-*`), con el arreglo de CVE-2026-9672 (lector GIF) |
| `libicu69`, `libicu74`, `libicu78`, `oniguruma5php`, `qdbm` | las de Remi | librerías que necesitan las ramas de arriba |

- **Tanda de seguridad de PHP del 19 de noviembre de 2026** (CVE-2026-129289, CVE-2026-115560, CVE-2026-126714,
  CVE-2026-129496, CVE-2026-129538 y siete más): todas las ramas de CentOS 8 de aquí ya la tienen (`php82`, `php74`, `php73`, `php72`, `php71`, `php70`, `php56`); y todas las de Ubuntu de aquí también (ver arriba). Con ella,
  `session.upload_progress.enabled` queda **apagado por defecto** (la misma mitigación que publican Remi y Sury para
  CVE-2026-115560): ponlo a `On` en `php.ini` solo si alguna aplicación necesita el progreso de subida.
- Todos los paquetes están **firmados** con la misma clave que el repositorio apt, y los metadatos también.
- El código (`.src.rpm`) está en `el8/SRPMS/` y el registro de la compilación, junto a los paquetes, en
  `el8/x86_64/<rama>/` (`module-php-remi-7.X/` en los módulos, cuyo código es `php-7.X…el8.legacy.src.rpm`).
- **Módulos:** el repositorio publica su propio documento del módulo `php:remi-7.X` (`el8/modules.yaml`), que solo
  lista los paquetes de aquí. Con el flujo activado, `dnf` los ve junto a los de Remi e instala la compilación más
  nueva; con el flujo desactivado, o con otro, no los ve. El resto del flujo (`php-pecl-*`, `php-pear`…) sigue siendo de Remi.
- Las extensiones `oci8` no están (necesitan el cliente de Oracle). Si está instalado el `php73-php-oci8` de Remi
  (o el `php-oci8` del módulo), `dnf` no puede actualizar esa rama hasta quitarlo.
- **Xdebug:** con las propias compilaciones 7.3 y 7.4 de Remi (SCL y módulos por igual), Xdebug 3.1 tumba el
  trabajador de PHP-FPM cuando una petición acaba por `exit()`, por tiempo, por un error fatal o por una excepción.
  Todos los paquetes 7.3 y 7.4 de aquí llevan el arreglo.

**Qué necesitas, según lo que tenga la máquina:**

| La máquina usa… | Haz esto |
|---|---|
| PHP 7.2, 7.3 o 7.4 del **módulo** (`php:remi-7.X`: `php-fpm`, `/etc/php.ini`) | Sigue con el módulo. Añade este repositorio y haz `dnf upgrade 'php-*' gd3php`. **No instales `php7X-php-*`** (mira el aviso de abajo). |
| PHP 8.2 del **módulo** (`php:remi-8.2`) | Sigue con el módulo y haz `dnf upgrade gd3php`: el módulo ya tiene todos los arreglos de PHP y solo le falta el de GD. **No instales `php82-php-*`**. |
| PHP 5.6, 7.0, 7.1, 7.2, 7.3 o 7.4 del **SCL** de Remi (`php56-php-*` … `php74-php-*`) | `dnf upgrade 'php56*' 'php7*' gd3php` |
| PHP 8.2 del **SCL** de Remi | `dnf upgrade gd3php` (el `php82` de aquí es la misma compilación que la de Remi) |

**Antes de empezar.** Estos paquetes se compilan y se prueban en **CentOS 8.5.2111**; también funcionan en CentOS
Stream 8, que es más nuevo. Los dos están ya en `vault.centos.org` (`mirrorlist.centos.org` ya no resuelve). En
8.0–8.4, primero hay que subir a 8.5, `rpm` y `dnf` antes que lo demás:

```bash
sed -i -e 's|^mirrorlist=|#mirrorlist=|' -e 's|^#baseurl=http://mirror.centos.org|baseurl=http://vault.centos.org|' /etc/yum.repos.d/CentOS-*
dnf upgrade --releasever=8.5.2111 rpm dnf && dnf upgrade --releasever=8.5.2111
```

Repite el `sed` después de cualquier actualización que vuelva a traer ficheros `.repo` con `mirrorlist=`.

Los paquetes de este repositorio también se verifican con el rpm de CentOS 8.0–8.2 (su cabecera de firma ocupa
4 KB; el error `signature hdr data: BAD … out of range` viene de paquetes de CentOS Stream, no de estos). El
`remi-release` de Remi pide EL 8.10, que CentOS 8 nunca tuvo: si está instalado, añade `excludepkgs=remi-release` a
`/etc/dnf/dnf.conf` para que `dnf upgrade` no se pare en él. Este repositorio no necesita el de Remi.

**Instalación** (como root). Necesita **EPEL**, igual que Remi:

```bash
dnf install -y epel-release
curl -fsSL https://raw.githubusercontent.com/Nebur692/php-legacy-ubuntu/main/php-legacy-el8.repo \
  -o /etc/yum.repos.d/php-legacy-el8.repo
dnf upgrade gd3php 'php73*'     # lo que diga la tabla de arriba; enseña la huella de la clave, acéptala solo si es
                                # FD5D E92B 886F 8114 4ECB  14D2 85CC A24C 9890 D527
systemctl restart php73-php-fpm httpd 2>/dev/null; true
```

Puede convivir con el repositorio de Remi: las versiones de aquí son más nuevas, así que `dnf` elige estas, y las
extensiones PECL de Remi (`php73-php-pecl-*`) siguen funcionando.

> ⚠️ **Instalar `phpXX-php-fpm` cambia Apache para todas las webs.** Igual que los paquetes de Remi, añade
> `/etc/httpd/conf.d/phpXX-php.conf`, que manda **todos** los `.php` a
> `/var/opt/remi/phpXX/run/php-fpm/www.sock` en cuanto Apache se recarga, y **no** arranca ese servicio. En una
> máquina que sirve PHP con el módulo (`php.conf` → `/run/php-fpm/www.sock`) las webs dan 502/503. O pasas antes al
> SCL (abajo) y solo entonces recargas Apache, o mantienes el módulo para todas las webs: comenta el bloque
> `<FilesMatch>` de `phpXX-php.conf` y apunta al socket del SCL solo los vhost que lo vayan a usar.

**Una instalación nueva del SCL** no se arranca sola: `systemctl enable --now php73-php-fpm`. Sus órdenes no están en
el `PATH`: usa la ruta completa (`/opt/remi/php73/root/usr/sbin/php-fpm -t`), `scl enable php73 -- php-fpm -t`, o la
orden `php73` para la línea de órdenes.

**Pasar una web del módulo al SCL** (solo si de verdad necesitas la rama del SCL):
- extensiones: `diff <(php -m) <(php73 -m)` e instala los `php73-php-<ext>` que falten;
- `php.ini` y `php.d/`: copia tus cambios (`memory_limit`, `max_execution_time`, `upload_max_filesize`…) a
  `/etc/opt/remi/php73/php.ini` y `/etc/opt/remi/php73/php.d/`;
- el pool: `/etc/php-fpm.d/www.conf` → `/etc/opt/remi/php73/php-fpm.d/www.conf` (`user`, `group`, `listen`,
  `slowlog`, `php_admin_value[error_log]`, `php_value[session.save_path]`);
- `systemctl enable --now php73-php-fpm`, después `systemctl reload httpd` y después `systemctl disable --now php-fpm`;
- las sesiones pasan a `/var/opt/remi/php73/lib/php/session`: quien estuviera conectado tendrá que volver a entrar.

**Comprobarlo:** `rpm -q php73-php-common gd3php` (o `php56`/`php70`/`php71`/`php72`/`php74`) tiene que acabar en `.el8.legacy` (`php82-*` acaba en
`.el8.remi`: es la compilación de Remi y está bien), y `rpm -q --changelog php73-php-common | head` enseña los
arreglos añadidos.

**Mantenerlo:** `tools/build-el8.sh <fichero.src.rpm> <scl> <carpeta-salida>` recompila una rama en un contenedor
CentOS 8.5 de usar y tirar, y `tools/verify/run-el8.sh <carpeta-antes> <carpeta-después> <scl>` instala las dos
compilaciones en un CentOS 8.5 limpio y las compara (huella y la suite completa de PHP con MariaDB y PostgreSQL,
prueba a prueba). Deja los paquetes en `el8/x86_64/<rama>/` (el código en `el8/SRPMS/`) y ejecuta
`tools/publish-el8.sh <clave-privada.asc>`. Firma lo que aún no esté firmado, comprueba cada paquete contra la clave
publicada y regenera y firma los metadatos. Después, commit y push. Para un módulo, compila el código no SCL de
Remi con `-` como SCL y `MOD=php:remi-7.X DIST=.module_php.7.X.el8.legacy`, con `IMG=` apuntando a una imagen de
CentOS 8.5 que ya tenga `lmdb-devel` (sus repositorios no lo traen), compara con `run-el8.sh <antes> <después> php:remi-7.X`, deja los paquetes en
`el8/x86_64/module-php-remi-7.X/` y ejecuta `tools/modules-el8.sh` antes de `publish-el8.sh`.

**Quitarlo:** `rm /etc/yum.repos.d/php-legacy-el8.repo`. Los paquetes instalados se quedan como están.

### 💙 Apoya el proyecto

Sin el apoyo de la comunidad estos proyectos no serían posibles. Si te ha resultado útil, puedes apoyarlo en
[Ko-fi](https://ko-fi.com/nebur69265723) o [PayPal](https://paypal.me/0SkillS) — cualquier aportación ayuda a
seguir manteniéndolo.

### ⚠️ Aviso

Recompilaciones no oficiales. Sin relación con el proyecto PHP, Ondřej Surý, Debian, Canonical, Remi Collet ni Red Hat. Todo el
trabajo de empaquetado es de Ondřej Surý y del equipo PHP de Debian (Ubuntu) y de Remi Collet (CentOS); este repositorio solo lo recompila para
versiones antiguas. Úsalo bajo tu responsabilidad.
