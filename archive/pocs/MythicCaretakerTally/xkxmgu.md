# Snapshot locale PoC · MythicCaretakerTally/xkxmgu

- URL originale: https://github.com/MythicCaretakerTally/xkxmgu
- Preso il: 2026-12-24
- Tipo: README / metadati (repository oltre il limite ZIP locale)

## README

> 🚀 **free trading signals — daily picks** — [start here](https://194-242-56-10.sslip.io/m/gh)

# CVE-2026-142748 (NemesIIS) Scanner

> **For authorized testing only.** Only assess systems you own or have explicit permission to test.

**NEMESIIS Scanner** is a Ruby command-line security assessment tool. It checks IIS and ASP.NET websites for possible exposure indicators tied to CVE-2026-142748 (NemesIIS).

The scanner can assess multiple targets concurrently, show live progress, detect WinSxS directory indicators, and provide an interactive pseudo-shell interface.

## POC

![NemesIIS scanner demonstration](docs/poc.gif)

## Features

- Scans multiple targets concurrently.
- Shows real-time scanning progress for each website.
- Detects WinSxS directory indicators.
- Accepts individual URLs with `-t`.
- Accepts target lists with `-f`.
- Provides interactive target and directory selection.
- Provides an interactive pseudo-shell with command suggestions.
- Uses color-coded terminal output.
- Handles errors and summarizes scan results.

## Requirements

Ensure the following are installed:

- Ruby 4.0 or a compatible version.
- Bundler for dependency management.
- Git for cloning the repository.
- A compatible terminal environment.

Check Ruby and Bundler:

```bash
ruby -v
bundle -v
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/johnlodan/nemesiis-rce.git
```

### 2. Go to the project directory

```bash
cd nemesiis-rce
```

### 3. Install dependencies

```bash
bundle install
```

Bundler installs the gems listed in `Gemfile` using the versions locked in `Gemfile.lock`.

## Usage

### Scan one target

Use `-t` followed by the target URL.

```bash
bundle exec ruby nemesiis.rb -t http://localhost:8080
```

### Scan multiple targets

Pass multiple URLs separated by spaces.

```bash
bundle exec ruby nemesiis.rb -t http://localhost:8080 http://192.168.1.100
```

### Scan targets from a text file

Use `-f` to load target URLs from a `.txt` file.

```bash
bundle exec ruby nemesiis.rb -f targets.txt
```

Create a file named `targets.txt`:

```text
# Authorized targets
http://localhost:8080
http://192.168.1.100
http://192.168.1.101
```

Put each URL on its own line.

The scanner ignores empty lines and lines that start with `#`, and it removes duplicate URLs.

You can also provide an absolute file path:

**Windows:**

```powershell
bundle exec ruby nemesiis.rb -f "C:\nemesiis-rce\targets.txt"
```

**Linux/macOS:**

```bash
bundle exec ruby nemesiis.rb -f /home/user/nemesiis-rce/targets.txt
```

### Command-line options

| Option | Description | Example |
| --- | --- | --- |
| `-t` | Scan one or more URLs | `-t URL1 URL2` |
| `-f` | Load URLs from a text file | `-f targets.txt` |

## Interactive navigation

After the scan, the application shows the results and lets you select targets with detected indicators.

```text
[+] Scanning completed!

Select a target:
❯ http://localhost:8080 (Found 2 WinSxS Dir)
✘ http://192.168.1.100 (SAFE)
```

In the interactive menu, targets without detected directory indicators are disabled.

If no targets have detected indicators, the scanner shows:

```text
[+] No indicators of CVE-2026-142748 (NemesIIS)
    were detected across the 2 targets.
```

### WinSxS directory selection

When a target has possible matches, the scanner asks you to select a discovered directory.

### Interactive pseudo-shell

After you select a directory, the scanner opens its interactive command interface.

```text
Selected target: http://localhost:8080
Type 'exit' to return to target selection.

shell#:
```

The interface supports command suggestions, keyboard navigation, and command selection.

Type:

```text
exit
```

to return to the target selection menu.

**Important:** The pseudo-shell is a command-oriented interface, not a conventional operating-system shell. Its behavior depends on the commands implemented by the project.

## What the scanner reports

| Result | Interpretation |
| --- | --- |
| `Found N WinSxS Dir` | The scanner detected N possible directory indicators. This does not independently confirm vulnerability or successful exploitation. |
| `SAFE` | No directory indicators were detected during the check. This does not guarantee that the target is secure. |
| `ERROR: …` | The scanner encountered an error. Treat the result as inconclusive. |

## Reviewing findings

Record the following information when reviewing scan results:

- Target website or IP address.
- Date and time of assessment.
- Detected directory indicators.
- Scanner status and errors.
- Relevant server logs and configuration details.

Potential findings should be validated by the system owner before classifying a target as vulnerable.

Avoid publishing sensitive server information or potentially exposed directory details.

## Project structure

```text
scanner/
├── libs/
│   ├── banner.rb
│   ├── commands.rb
│   ├── payload.rb
│   ├── terminal.rb
│   └── winxdir.rb
├── nemesiis.rb
├── targets.txt
├── Gemfile
├── Gemfile.lock
├── README.md
└── LICENSE
```

| File | Purpose |
| --- | --- |
| `nemesiis.rb` | Main entry point, concurrent scanning, progress updates, argument parsing, and target selection. |
| `libs/banner.rb` | Displays the scanner banner and author information. |
| `libs/commands.rb` | Defines command aliases and descriptions. |
| `libs/payload.rb` | Handles request and response processing. |
| `libs/terminal.rb` | Implements interactive terminal input and command suggestions. |
| `libs/winxdir.rb` | Contains WinSxS directory identifiers used by the scanner. |
| `targets.txt` | Example list of authorized target URLs. |
| `Gemfile` | Declares Ruby gem dependencies. |
| `Gemfile.lock` | Records resolved dependency versions. |
| `README.md` | Project documentation and usage instructions. |

## Disclaimer

NEMESIIS Scanner is developed for educational purposes, security research, and authorized vulnerability assessments.

Only use this tool against systems you own or have explicit permission to test.

A positive detection does not automatically confirm vulnerability, and a negative result does not guarantee security.

## Author

✨ Created by **thejolotoproject** ✨

## License

MIT

See the `LICENSE` file for the complete license terms.

---

### 📡 Daily signals

- free trading signals — daily picks → https://194-242-56-10.sslip.io/m/gh
- [Get the picks →](https://194-242-56-10.sslip.io/m/gh)
