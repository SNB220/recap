"""CLI command handling for Recap."""

import argparse
import os
import sys
from typing import Optional
from db import Database
from config import APP_DESCRIPTION, MESSAGES, APP_VERSION


class RecapCLI:
    """Command-line interface for Recap."""

    def __init__(self):
        """Initialize CLI with database."""
        self.db = Database()
        self.parser = self._create_parser()

    def _create_parser(self) -> argparse.ArgumentParser:
        """Create and configure argument parser."""
        parser = argparse.ArgumentParser(
            prog="recap",
            description=APP_DESCRIPTION,
            epilog=MESSAGES["help"].strip(),
            formatter_class=argparse.RawDescriptionHelpFormatter,
        )

        parser.add_argument("--version", action="version", version=f"%(prog)s {APP_VERSION}")

        subparsers = parser.add_subparsers(dest="command", help="Commands")

        add_parser = subparsers.add_parser(
            "add", aliases=["save"], help="Add a note (alias: save)"
        )
        add_parser.add_argument("tool", help="Name of the tool or subject")
        add_parser.add_argument(
            "-t", "--tag", default="general", help="Tag for the note (default: general)"
        )
        add_parser.add_argument(
            "-c", "--content", help="Note text; omit to enter it interactively"
        )
        add_parser.add_argument(
            "--replace",
            action="store_true",
            help="Replace the existing note instead of appending to it",
        )

        list_parser = subparsers.add_parser(
            "list", aliases=["tags"], help="List all notes, or tags for a tool (alias: tags)"
        )
        list_parser.add_argument("tool", nargs="?", help="Tool name")
        list_parser.add_argument(
            "-q", "--quick", action="store_true", help="Print tags on one line"
        )

        subparsers.add_parser("tools", help="List all tools with saved notes")

        show_parser = subparsers.add_parser(
            "show", aliases=["notes"], help="Show a tool's notes, optionally filtered by tag"
        )
        show_parser.add_argument("tool", help="Tool name")
        show_parser.add_argument("-t", "--tag", help="Show notes for this tag only")

        remove_parser = subparsers.add_parser(
            "remove", aliases=["delete"], help="Delete a tag and its notes (alias: delete)"
        )
        remove_parser.add_argument("tool", help="Tool name")
        remove_parser.add_argument("-t", "--tag", required=True, help="Tag to delete")
        remove_parser.add_argument(
            "-y", "--yes", action="store_true", help="Skip the confirmation prompt"
        )

        find_parser = subparsers.add_parser(
            "find", aliases=["search"], help="Search saved notes (alias: search)"
        )
        find_parser.add_argument("keyword", help="Text to search for")
        find_parser.add_argument("--tool", help="Limit results to a tool")
        find_parser.add_argument("--tag", help="Limit results to a tag")
        find_parser.add_argument(
            "--limit", type=self._positive_int, default=20, help="Maximum results (default: 20)"
        )

        # Export command
        export_parser = subparsers.add_parser("export", help="Export notes to a file")
        export_parser.add_argument("tool", nargs="?", help="Tool to export (default: all tools)")
        export_parser.add_argument(
            "-f", "--format", choices=["md", "txt"], default="md", help="File format (default: md)"
        )
        export_parser.add_argument(
            "-o", "--output", help="Output path (default: recap_export.<format>)"
        )

        return parser

    @staticmethod
    def _positive_int(value: str) -> int:
        """Parse a positive integer argument."""
        try:
            number = int(value)
        except ValueError as exc:
            raise argparse.ArgumentTypeError("must be a positive integer") from exc
        if number <= 0:
            raise argparse.ArgumentTypeError("must be a positive integer")
        return number

    @staticmethod
    def _read_note_line() -> str:
        """Read a note line without exposing prior lines through console history."""
        if os.name != "nt" or not sys.stdin.isatty():
            return input()

        import msvcrt

        characters = []
        cursor = 0
        while True:
            char = msvcrt.getwch()

            if char in ("\x00", "\xe0"):
                key = msvcrt.getwch()
                if key == "K" and cursor > 0:
                    sys.stdout.write("\b")
                    cursor -= 1
                elif key == "M" and cursor < len(characters):
                    sys.stdout.write(characters[cursor])
                    cursor += 1
                elif key == "S" and cursor < len(characters):
                    del characters[cursor]
                    tail = "".join(characters[cursor:])
                    sys.stdout.write(tail + " " + "\b" * (len(tail) + 1))
                sys.stdout.flush()
                continue

            if char in ("\r", "\n"):
                sys.stdout.write("\n")
                return "".join(characters)
            if char == "\x03":
                raise KeyboardInterrupt
            if char == "\x08":
                if cursor > 0:
                    del characters[cursor - 1]
                    cursor -= 1
                    tail = "".join(characters[cursor:])
                    sys.stdout.write("\b" + tail + " " + "\b" * (len(tail) + 1))
                    sys.stdout.flush()
                continue
            if char.isprintable():
                characters.insert(cursor, char)
                tail = "".join(characters[cursor + 1 :])
                sys.stdout.write(char + tail + "\b" * len(tail))
                cursor += 1
                sys.stdout.flush()

    def run(self, args: list = None) -> int:
        """Run CLI with given arguments. Returns exit code."""
        try:
            command_args = list(args) if args is not None else sys.argv[1:]
            commands = {
                "add",
                "save",
                "list",
                "tags",
                "tools",
                "show",
                "notes",
                "remove",
                "delete",
                "find",
                "search",
                "export",
            }
            if (
                command_args
                and not command_args[0].startswith("-")
                and command_args[0] not in commands
            ):
                command_args.insert(0, "show")
            parsed_args = self.parser.parse_args(command_args)

            if not parsed_args.command:
                self.parser.print_help()
                return 0

            command = parsed_args.command
            command = {
                "save": "add",
                "tags": "list",
                "notes": "show",
                "delete": "remove",
                "search": "find",
            }.get(command, command)
            handler = getattr(self, f"cmd_{command}", None)
            if handler is None:
                self.parser.error(f"unsupported command: {command}")
            return handler(parsed_args)

        except KeyboardInterrupt:
            print("\nAborted.")
            return 130
        except Exception as e:
            print(f"Error: {e}")
            return 1
        finally:
            self.db.close()

    # Command implementations
    def cmd_add(self, args) -> int:
        """Handle add command."""
        tool_name = args.tool.strip()
        tag_name = args.tag.strip()
        content = args.content

        if not tool_name or not tag_name:
            print("Error: Tool and tag names cannot be empty.")
            return 1

        tool_id = self.db.get_or_create_tool(tool_name) if self.db.tool_exists(tool_name) else None
        tag_exists = tool_id is not None and self.db.tag_exists(tool_id, tag_name)
        interactive = content is None

        if tag_exists and interactive and not args.replace:
            # Prompt user for merge/replace
            choice = input(
                f"Tag '{tag_name}' already exists for '{tool_name}'. "
                "[a]ppend/[r]eplace/[c]ancel? "
            ).strip().lower()
            if choice == "c":
                print("Cancelled.")
                return 0
        elif args.replace:
            choice = "r"
        elif interactive:
            choice = "a"  # Default to append for new tags
        else:
            choice = "a"  # Append if content provided via CLI

        # Get content if not provided
        if interactive:
            print(f"Enter note content for {tool_name} / {tag_name} (press Enter twice to finish):")
            lines = []
            empty_count = 0
            while True:
                line = self._read_note_line()
                if line == "":
                    empty_count += 1
                    if empty_count >= 2:
                        break
                    lines.append(line)
                else:
                    empty_count = 0
                    lines.append(line)
            content = "\n".join(lines).rstrip()

        if not content:
            print("Error: Content cannot be empty.")
            return 1

        if tool_id is None:
            tool_id = self.db.get_or_create_tool(tool_name)
        tag_id = self.db.get_or_create_tag(tool_id, tag_name)

        # Save or update note
        if tag_exists and choice == "a":
            # Append to existing notes
            existing = self.db.get_latest_note(tag_id) or ""
            combined = existing + "\n---\n" + content if existing else content
            self.db.update_note(tag_id, combined)
            print(f"Appended note to {tool_name}/{tag_name}")
        elif tag_exists and choice == "r":
            # Replace existing notes
            self.db.update_note(tag_id, content)
            print(f"Replaced note for {tool_name}/{tag_name}")
        else:
            # New tag
            self.db.save_note(tag_id, content)
            print(f"Saved note to {tool_name}/{tag_name}")

        return 0

    def cmd_list(self, args) -> int:
        """List every note, or tags for a specified tool."""
        if args.tool is None:
            notes = self.db.get_all_notes_by_tag()
            if not notes:
                print("No notes have been saved yet.")
                return 0

            print(f"Notes ({len(notes)}):")
            for tool_name, tag_name, content in notes:
                print(f"\n{tool_name} / {tag_name}:")
                print(content)
            return 0

        tool_name = args.tool.strip()

        if not self.db.tool_exists(tool_name):
            print(f"No notes found for tool '{tool_name}'.")
            return 0

        tool_id = self.db.get_or_create_tool(tool_name)
        tags = self.db.get_tags_for_tool(tool_id)

        if not tags:
            print(f"No tags found for tool '{tool_name}'.")
            return 0

        if args.quick:
            print(", ".join(tags))
            return 0

        print(f"Tags for '{tool_name}' ({len(tags)}):")
        for i, tag in enumerate(tags, 1):
            print(f"  {i}. {tag}")

        return 0

    def cmd_tools(self, _args) -> int:
        """Handle tools command."""
        tools = self.db.get_all_tools()
        if not tools:
            print("No tools have notes yet. Add one with: recap add <tool>")
            return 0

        print(f"Tools ({len(tools)}):")
        for tool in tools:
            print(f"  {tool}")
        return 0

    def cmd_show(self, args) -> int:
        """Handle show command."""
        tool_name = args.tool.strip()

        if not self.db.tool_exists(tool_name):
            print(f"Tool '{tool_name}' not found.")
            return 1

        tool_id = self.db.get_or_create_tool(tool_name)

        if args.tag is None:
            notes = self.db.get_notes_for_tool(tool_id)
            if not notes:
                print(f"No notes found for tool '{tool_name}'.")
                return 0

            print(f"\n{'='*60}")
            print(f"Notes for {tool_name}")
            print(f"{'='*60}")
            for tag_name, content in notes:
                print(f"\n{tool_name} / {tag_name}:")
                print(content)
            print(f"{'='*60}\n")
            return 0

        tag_name = args.tag.strip()

        if not self.db.tag_exists(tool_id, tag_name):
            print(f"Tag '{tag_name}' not found for tool '{tool_name}'.")
            return 1

        cursor = self.db.execute(
            "SELECT id FROM tags WHERE tool_id = ? AND tag_name = ?",
            (tool_id, tag_name),
        )
        tag_id = cursor.fetchone()[0]

        notes = self.db.get_notes_for_tag(tag_id)

        if not notes:
            print(f"No notes found for {tool_name}/{tag_name}.")
            return 0

        print(f"\n{'='*60}")
        print(f"Notes: {tool_name} / {tag_name}")
        print(f"{'='*60}")
        for note in notes:
            print(note)
        print(f"{'='*60}\n")

        return 0

    def cmd_remove(self, args) -> int:
        """Handle remove command."""
        tool_name = args.tool.strip()
        tag_name = args.tag.strip()

        if not self.db.tool_exists(tool_name):
            print(f"Tool '{tool_name}' not found.")
            return 1

        tool_id = self.db.get_or_create_tool(tool_name)

        if not self.db.tag_exists(tool_id, tag_name):
            print(f"Tag '{tag_name}' not found for tool '{tool_name}'.")
            return 1

        if not args.yes:
            confirm = input(
                f"Delete '{tag_name}' and its notes from '{tool_name}'? (yes/no): "
            ).strip().lower()
            if confirm != "yes":
                print("Cancelled.")
                return 0

        if self.db.delete_tag(tool_id, tag_name):
            print(f"Deleted {tool_name}/{tag_name}")
            return 0
        else:
            print("Error: Failed to delete tag.")
            return 1

    def cmd_find(self, args) -> int:
        """Handle find command."""
        keyword = args.keyword.strip()

        if not keyword:
            print("Error: Keyword cannot be empty.")
            return 1

        tool_name = args.tool.strip() if args.tool else None
        tag_name = args.tag.strip() if args.tag else None
        results = self.db.search_notes(
            keyword, tool_name=tool_name, tag_name=tag_name, limit=args.limit
        )

        if not results:
            print(f"No notes found matching '{keyword}'.")
            return 0

        print(f"Search results for '{keyword}' ({len(results)}):")
        print(f"{'='*60}")

        for tool_name, tag_name, content in results:
            print(f"\n{tool_name} / {tag_name}:")
            print(f"{content[:200]}{'...' if len(content) > 200 else ''}")

        print(f"{'='*60}\n")
        return 0

    def cmd_export(self, args) -> int:
        """Handle export command."""
        tool_name = args.tool
        export_format = args.format
        output_file = args.output

        if not output_file:
            output_file = f"recap_export.{export_format}"

        if tool_name and not self.db.tool_exists(tool_name):
            print(f"Error: Tool '{tool_name}' not found.")
            return 1

        try:
            with open(output_file, "w", encoding="utf-8") as f:
                if export_format == "md":
                    self._export_markdown(f, tool_name)
                elif export_format == "txt":
                    self._export_text(f, tool_name)

            print(f"Exported to {output_file}")
            return 0
        except Exception as e:
            print(f"Error exporting: {e}")
            return 1

    def _export_markdown(self, f, tool_name: Optional[str]):
        """Export notes to markdown format."""
        f.write("# Recap Export\n\n")

        if tool_name:
            tool_id = self.db.get_or_create_tool(tool_name)
            tags = self.db.get_tags_for_tool(tool_id)

            f.write(f"## {tool_name}\n\n")
            for tag in tags:
                cursor = self.db.execute(
                    "SELECT id FROM tags WHERE tool_id = ? AND tag_name = ?",
                    (tool_id, tag),
                )
                tag_id = cursor.fetchone()[0]
                notes = self.db.get_notes_for_tag(tag_id)

                f.write(f"### {tag}\n\n")
                for note in notes:
                    f.write(f"```\n{note}\n```\n\n")
        else:
            all_notes = self.db.get_all_notes_by_tag()
            current_tool = None

            for tool, tag, content in all_notes:
                if tool != current_tool:
                    current_tool = tool
                    f.write(f"## {tool}\n\n")

                f.write(f"### {tag}\n\n")
                f.write(f"```\n{content}\n```\n\n")

    def _export_text(self, f, tool_name: Optional[str]):
        """Export notes to text format."""
        f.write("RECAP EXPORT\n")
        f.write("=" * 60 + "\n\n")

        if tool_name:
            tool_id = self.db.get_or_create_tool(tool_name)
            tags = self.db.get_tags_for_tool(tool_id)

            f.write(f"TOOL: {tool_name}\n")
            f.write("-" * 60 + "\n\n")

            for tag in tags:
                cursor = self.db.execute(
                    "SELECT id FROM tags WHERE tool_id = ? AND tag_name = ?",
                    (tool_id, tag),
                )
                tag_id = cursor.fetchone()[0]
                notes = self.db.get_notes_for_tag(tag_id)

                f.write(f"TAG: {tag}\n")
                for note in notes:
                    f.write(f"{note}\n")
                f.write("\n")
        else:
            all_notes = self.db.get_all_notes_by_tag()
            current_tool = None

            for tool, tag, content in all_notes:
                if tool != current_tool:
                    current_tool = tool
                    f.write(f"TOOL: {tool}\n")
                    f.write("-" * 60 + "\n\n")

                f.write(f"TAG: {tag}\n")
                f.write(f"{content}\n\n")
