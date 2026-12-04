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

## Install

Run directly from a checkout:

```console
python main.py --help
```

Or install the package in editable mode to use the `recap` command:

```console
python -m pip install -e .
recap --help
```

On Windows, `recap.bat` can be used from its folder or added to `PATH`.

## Quick start

```console
recap add nmap --tag basics --content "Service detection reference"
recap add wireshark --tag filters
recap tools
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
| `recap list TOOL [--quick]` | List a tool's tags (`tags` is an alias). |
| `recap tools` | List all tools that have saved notes. |
| `recap show TOOL --tag TAG` | Display notes for a tag (`notes` is an alias). |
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

Recap stores its SQLite database at `~/.recap/recap.db` (for example,
`C:\Users\<you>\.recap\recap.db` on Windows).
