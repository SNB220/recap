# Recap

Recap is a local-first command-line notebook for saving, organizing, finding, and
exporting quick reference notes. Notes are stored in SQLite on your computer; no
external services or runtime dependencies are required.

## Features

- Save notes by tool and tag, interactively or directly from the command line.
- Append to or replace an existing tag's note.
- Browse tools and tags, or display a specific note.
- Search notes with optional tool/tag filters and a result limit.
- Export one tool or your whole library as Markdown or plain text.
- Remove a tag and its notes with a confirmation prompt or `--yes`.
- Use familiar command aliases (`save`, `notes`, `tags`, `search`, `delete`).

## Installation

### Requirements

- Python 3.8 or newer.
- Git to install directly from GitHub.
- SQLite is included with Python; Recap has no third-party runtime dependencies.

### Recommended: install `recap` as a global command

Recap uses [pipx](https://pipx.pypa.io/stable/), which installs Python command-line
apps in isolated environments and makes their commands available in your shell.
First install pipx for your operating system:

#### Windows (PowerShell)

```powershell
py -m pip install --user pipx
py -m pipx ensurepath
```

Close and reopen PowerShell so the updated `PATH` is loaded.

#### macOS

With [Homebrew](https://brew.sh/):

```console
brew install pipx
pipx ensurepath
```

Close and reopen Terminal after `pipx ensurepath`.

#### Linux

On Debian or Ubuntu:

```console
sudo apt update
sudo apt install pipx
pipx ensurepath
```

On other distributions, install pipx using your distribution's package manager
or follow the [pipx installation guide](https://pipx.pypa.io/stable/installation/).
Do not use `sudo pip install`.

#### Install Recap from GitHub

After installing pipx and reopening your terminal, run this on Windows, macOS,
or Linux:

```console
pipx install git+https://github.com/SNB220/recap.git
recap --help
recap --version
```

The `recap` command is now available from any directory. To update or uninstall:

```console
pipx upgrade recap
pipx uninstall recap
```

### Run from a clone

If you prefer not to install a global command, clone the repository and run the
entry point directly.

Windows (PowerShell):

```powershell
git clone https://github.com/SNB220/recap.git
Set-Location recap
py main.py --help
```

macOS or Linux:

```console
git clone https://github.com/SNB220/recap.git
cd recap
python3 main.py --help
```

On Windows, `recap.bat` is also provided. Run `.\recap.bat --help` from the
repository folder; to use it from elsewhere, add the repository folder to your
user `PATH` and ensure Python is available as `python`.

### Development install

To edit Recap and have the `recap` command use your working copy, create a
virtual environment in the cloned repository.

Windows (PowerShell):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
recap --help
```

macOS or Linux:

```console
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
recap --help
```

The command is available while the virtual environment is activated. To leave
it, run `deactivate`. On Linux distributions that restrict system-wide pip
installs, use a virtual environment or pipx as shown above.

### Troubleshooting command lookup

If your shell reports that `recap` is not found:

- Reopen the terminal after running `pipx ensurepath`.
- Check that pipx's application directory is on `PATH`; run `pipx ensurepath`
  again if needed.
- Windows: use `where.exe recap`. macOS/Linux: use `command -v recap`.
- For a development install, activate `.venv` before running `recap`.

## Quick start

```console
recap add nmap --tag basics --content "Service detection reference"
recap add wireshark --tag filters
recap list
recap tools
recap nmap
recap list nmap
recap show nmap --tag basics
recap find "service detection" --tool nmap
recap export --format md --output reference.md
```

When `--content` is omitted, Recap prompts for note text. When `--tag` is
omitted, the note is saved under `general`. Adding to an existing tag appends
by default; use `--replace` to replace it, or choose append, replace, or cancel
in the interactive prompt.

## Commands

| Command | Purpose |
| --- | --- |
| `recap add TOOL [--tag TAG] [--content TEXT]` | Save a note (`save` is an alias). |
| `recap list` | List all saved notes with their tool names and tags. |
| `recap list TOOL [--quick]` | List a tool's tags (`tags` is an alias). |
| `recap tools` | List all tools that have saved notes. |
| `recap TOOL` | Display all saved notes for that tool. |
| `recap show TOOL [--tag TAG]` | Display all notes for a tool, or filter by tag (`notes` is an alias). |
| `recap find QUERY [--tool TOOL] [--tag TAG] [--limit N]` | Search notes (`search` is an alias; default limit is 20). |
| `recap remove TOOL --tag TAG [--yes]` | Delete a tag and its notes (`delete` is an alias). |
| `recap export [TOOL] [--format md\|txt] [--output PATH]` | Export a tool or the full library. |
| `recap --help` / `recap COMMAND --help` | Show general or command-specific help. |

Short options `-t`, `-c`, `-f`, `-o`, `-q`, and `-y` are available for their
corresponding long options.

### Examples

```console
# Add a note without specifying a tag (uses "general")
recap add git --content "Useful command reference"

# List all saved notes with their tool names and tags
recap list

# Append or replace a tag's current note
recap add git --tag basics --content "Another note"
recap add git --tag basics --content "Updated note" --replace

# Search only notes associated with a specific tool or tag
recap find "proxy" --tool burp --limit 5

# Remove without an interactive confirmation prompt
recap remove git --tag old --yes

# Export one tool or all saved notes
recap export git --format txt --output git-notes.txt
recap export --output all-notes.md
```

## Data location

Recap creates its SQLite database automatically at `~/.recap/recap.db`. No
configuration file or environment variable is required.

- Windows: `C:\Users\<you>\.recap\recap.db`
- macOS: `/Users/<you>/.recap/recap.db`
- Linux: `/home/<you>/.recap/recap.db`

Back up this database file to preserve your notes. You can also export notes to
Markdown or plain text with `recap export`.
