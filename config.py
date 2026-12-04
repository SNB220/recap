"""Configuration and constants for Recap Tool."""

from pathlib import Path

# Database configuration
DB_DIR = Path.home() / ".recap"
DB_DIR.mkdir(exist_ok=True)
DB_PATH = DB_DIR / "recap.db"

# Application metadata
APP_NAME = "Recap"
APP_VERSION = "1.1.0"
APP_DESCRIPTION = (
    "A simple local library for saving, organizing, searching, and exporting notes."
)

# UI Messages
MESSAGES = {
    "welcome": f"Welcome to {APP_NAME} v{APP_VERSION}",
    "help": f"""
Examples:
  recap add nmap --tag basics --content "Service detection reference"
  recap list
  recap nmap
  recap show nmap --tag basics
  recap find "service detection" --tool nmap
  recap remove nmap --tag old --yes
  recap export --format md --output notes.md
""",
}

# Database schema
DB_SCHEMA = """
CREATE TABLE IF NOT EXISTS tools (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tool_name TEXT UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tool_id INTEGER NOT NULL,
    tag_name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tool_id) REFERENCES tools(id),
    UNIQUE(tool_id, tag_name)
);

CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tag_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tag_id) REFERENCES tags(id)
);
"""
