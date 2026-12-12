"""CLI entry point for orbit-observatory-145 MCP config platform fix."""

import argparse
import sys
from pathlib import Path

from .config import fix_mcp_config


def main() -> int:
    parser = argparse.ArgumentParser(
        description="orbit-observatory-145: MCP config platform compatibility tool"
    )
    parser.add_argument(
        "path",
        type=str,
        help="Path to .mcp.json file to fix",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute the fix (write changes to file).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show changes without modifying file (default).",
    )

    args = parser.parse_args()

    path = Path(args.path)

    if not path.exists():
        print(f"Error: File not found: {path}", file=sys.stderr)
        return 1

    if args.dry_run and args.execute:
        print("Error: --dry-run and --execute are mutually exclusive.", file=sys.stderr)
        return 1

    execute = args.execute and not args.dry_run
    changed, new_config = fix_mcp_config(path, dry_run=not execute)

    if changed:
        servers = list(new_config.get("mcpServers", {}).items())
        if servers:
            server_name, server_config = servers[0]
            command = server_config.get("command", "unknown")
            print(f"MCP config would be updated for platform compatibility.")
            print(f"  Server: {server_name}")
            print(f"  New command: {command}")
            print(f"  New args: {server_config.get('args', [])}")

        if execute:
            print(f"\nChanges written to: {path}")
        else:
            print(f"\nDry-run: use --execute to apply changes to {path}")
    else:
        print("No platform-inappropriate wrapper detected. Config is already "
              "compatible with current platform.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
