"""CLI command handling for Recap."""

import argparse
import os
import re
import sys
from typing import Optional
from db import Database
from config import APP_DESCRIPTION, APP_NAME, MESSAGES, APP_VERSION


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

        remove_tool_parser = subparsers.add_parser(
            "remove-tool",
            aliases=["delete-tool"],
            help="Delete a tool and all its tags and notes",
        )
        remove_tool_parser.add_argument("tool", help="Tool to delete")
        remove_tool_parser.add_argument(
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

    @staticmethod
    def _read_menu_key() -> str:
        """Read one menu key, including arrow keys, without line editing."""
        if os.name == "nt":
            import msvcrt

            key = msvcrt.getwch()
            if key in ("\x00", "\xe0"):
                return {
                    "H": "up",
                    "P": "down",
                    "K": "left",
                    "M": "right",
                }.get(msvcrt.getwch(), "")
            if key == "\r":
                return "enter"
            if key == "\x1b":
                return "escape"
            if key == "\x03":
                raise KeyboardInterrupt
            return key

        import select
        import termios
        import tty

        descriptor = sys.stdin.fileno()
        previous_settings = termios.tcgetattr(descriptor)
        try:
            tty.setraw(descriptor)
            key = os.read(descriptor, 1).decode("utf-8", errors="ignore")
            if key == "\x1b":
                if select.select([sys.stdin], [], [], 0.1)[0]:
                    sequence = os.read(descriptor, 2).decode("ascii", errors="ignore")
                    return {"[A": "up", "[B": "down", "[C": "right", "[D": "left"}.get(
                        sequence, "escape"
                    )
                return "escape"
            if key in ("\r", "\n"):
                return "enter"
            if key == "\x03":
                raise KeyboardInterrupt
            return key
        finally:
            termios.tcsetattr(descriptor, termios.TCSADRAIN, previous_settings)

    def _select_menu(self, title: str, options: list) -> Optional[int]:
        """Display an arrow-key menu and return the selected option index."""
        selected = 0
        line_count = len(options) + 2

        def render(redraw: bool = False):
            if redraw:
                sys.stdout.write(f"\x1b[{line_count}A")
            print(title)
            for index, option in enumerate(options):
                marker = ">" if index == selected else " "
                print(f" {marker} {option}")
            print("  Use Up/Down arrows, Enter to select, Esc to go back or exit.")
            sys.stdout.flush()

        render()
        while True:
            key = self._read_menu_key()
            if key == "up":
                selected = (selected - 1) % len(options)
                render(redraw=True)
            elif key == "down":
                selected = (selected + 1) % len(options)
                render(redraw=True)
            elif key == "enter":
                return selected
            elif key == "escape":
                return None

    def _run_main_menu(self) -> int:
        """Offer the command manual or guided interactive mode."""
        while True:
            choice = self._select_menu(
                f"{APP_NAME} {APP_VERSION} - Choose a mode",
                ["Manual (command reference)", "Interactive (guided menus)"],
            )
            if choice is None:
                print("Goodbye.")
                return 0
            if choice == 0:
                self.parser.print_help()
                input("Press Enter to return to the menu...")
            else:
                self._run_interactive_menu()

    def _run_interactive_menu(self):
        """Run the guided note-management menu."""
        options = [
            "Add a note",
            "Browse saved notes",
            "Search notes",
            "Export notes",
            "Delete a tag",
            "Delete a tool",
            "Back to mode selection",
        ]
        while True:
            choice = self._select_menu("Interactive mode - What would you like to do?", options)
            if choice is None or choice == len(options) - 1:
                return

            actions = [
                self._interactive_add,
                self._interactive_browse,
                self._interactive_search,
                self._interactive_export,
                self._interactive_remove,
                self._interactive_remove_tool,
            ]
            actions[choice]()
            input("\nPress Enter to return to the interactive menu...")

    def _interactive_add(self):
        tools = self.db.get_all_tools()
        if tools:
            action = self._select_menu(
                "Where would you like to save the note?",
                ["Choose an existing tool", "Create a new tool", "Back"],
            )
            if action is None or action == 2:
                return

            if action == 0:
                tool_index = self._select_menu("Choose an existing tool:", tools + ["Back"])
                if tool_index is None or tool_index == len(tools):
                    return
                tool = tools[tool_index]
            else:
                tool = input("New tool name: ").strip()
        else:
            print("No tools are saved yet. Create your first tool.")
            tool = input("Tool name: ").strip()

        if not tool:
            print("A tool name is required.")
            return

        tags = []
        append_existing = False
        if tool in tools:
            tool_id = self.db.get_or_create_tool(tool)
            tags = self.db.get_tags_for_tool(tool_id)

        if tags:
            tag_index = self._select_menu(
                f"Choose a tag for {tool}:",
                tags + ["Create a new tag", "Back"],
            )
            if tag_index is None or tag_index == len(tags) + 1:
                return
            if tag_index == len(tags):
                tag = input("New tag name: ").strip()
            else:
                tag = tags[tag_index]
                append_existing = True
        else:
            tag = input("Tag [general]: ").strip() or "general"

        if not tag:
            print("A tag name is required.")
            return

        self.cmd_add(
            argparse.Namespace(
                tool=tool,
                tag=tag,
                content=None,
                replace=False,
                append_existing=append_existing,
            )
        )

    def _interactive_browse(self):
        tools = self.db.get_all_tools()
        if not tools:
            print("No saved notes to browse yet.")
            return

        tool_index = self._select_menu("Choose a tool to browse:", tools + ["Back"])
        if tool_index is None or tool_index == len(tools):
            return

        tool = tools[tool_index]
        tool_id = self.db.get_or_create_tool(tool)
        tags = self.db.get_tags_for_tool(tool_id)
        tag_index = self._select_menu(
            f"Choose notes for {tool}:",
            ["All notes for this tool"] + tags,
        )
        if tag_index is None:
            return
        tag = None if tag_index == 0 else tags[tag_index - 1]
        self.cmd_show(argparse.Namespace(tool=tool, tag=tag))

    def _interactive_search(self):
        keyword = input("Search text: ").strip()
        if keyword:
            self.cmd_find(
                argparse.Namespace(keyword=keyword, tool=None, tag=None, limit=20)
            )
        else:
            print("Search text cannot be empty.")

    def _interactive_export(self):
        tool = input("Tool name (leave blank to export all): ").strip() or None
        format_index = self._select_menu("Choose an export format:", ["Markdown", "Plain text"])
        if format_index is None:
            return
        export_format = "md" if format_index == 0 else "txt"
        output = input(f"Output file [recap_export.{export_format}]: ").strip() or None
        self.cmd_export(
            argparse.Namespace(tool=tool, format=export_format, output=output)
        )

    def _interactive_remove(self):
        tools = self.db.get_all_tools()
        if not tools:
            print("No saved notes to delete.")
            return

        tool_index = self._select_menu("Choose a tool:", tools + ["Back"])
        if tool_index is None or tool_index == len(tools):
            return

        tool = tools[tool_index]
        tool_id = self.db.get_or_create_tool(tool)
        tags = self.db.get_tags_for_tool(tool_id)
        tag_index = self._select_menu(f"Choose a tag to delete from {tool}:", tags + ["Back"])
        if tag_index is None or tag_index == len(tags):
            return

        self.cmd_remove(argparse.Namespace(tool=tool, tag=tags[tag_index], yes=False))

    def _interactive_remove_tool(self):
        tools = self.db.get_all_tools()
        if not tools:
            print("No tools to delete.")
            return

        tool_index = self._select_menu("Choose a tool to delete:", tools + ["Back"])
        if tool_index is None or tool_index == len(tools):
            return

        self.cmd_remove_tool(argparse.Namespace(tool=tools[tool_index], yes=False))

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
                "remove-tool",
                "delete-tool",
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
                if sys.stdin.isatty():
                    return self._run_main_menu()
                self.parser.print_help()
                return 0

            command = parsed_args.command
            command = {
                "save": "add",
                "tags": "list",
                "notes": "show",
                "delete": "remove",
                "delete-tool": "remove-tool",
                "search": "find",
            }.get(command, command)
            handler = getattr(self, f"cmd_{command.replace('-', '_')}", None)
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
        append_existing = getattr(args, "append_existing", False)

        if tag_exists and interactive and not args.replace and not append_existing:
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

    def cmd_remove_tool(self, args) -> int:
        """Handle remove-tool command."""
        tool_name = args.tool.strip()
        if not tool_name:
            print("Error: Tool name cannot be empty.")
            return 1
        if not self.db.tool_exists(tool_name):
            print(f"Tool '{tool_name}' not found.")
            return 1

        if not args.yes:
            confirm = input(
                f"Delete tool '{tool_name}' and all its tags and notes? (yes/no): "
            ).strip().lower()
            if confirm != "yes":
                print("Cancelled.")
                return 0

        if self.db.delete_tool(tool_name):
            print(f"Deleted tool '{tool_name}' and all its tags and notes.")
            return 0
        print(f"Error: Failed to delete tool '{tool_name}'.")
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

        use_color = (
            sys.stdout.isatty()
            and "NO_COLOR" not in os.environ
            and os.environ.get("TERM") != "dumb"
        )
        matcher = re.compile(re.escape(keyword), re.IGNORECASE)
        for tool_name, tag_name, content in results:
            print(f"\n{tool_name} / {tag_name}")
            matching_lines = [
                line for line in content.splitlines() if matcher.search(line)
            ]
            if not matching_lines:
                print("  (matched tag; no matching text line)")
                continue

            for line in matching_lines:
                if use_color:
                    line = matcher.sub(
                        lambda match: f"\033[1;33m{match.group(0)}\033[0m",
                        line,
                    )
                print(f"  {line}")

        print()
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
