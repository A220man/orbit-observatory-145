"""Configuration parsing and platform-aware rewriting for .mcp.json files."""

import json
import sys
import copy
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# Windows-specific: cmd /c is needed because uvx is a .cmd/.exe shim
# and direct spawn does not apply PATHEXT. On macOS/Linux, `cmd` does not
# exist, so the wrapper must be removed.
WINDOWS_CMD_MARKER = "/c"
UVX_COMMAND = "uvx"


def detect_windows_wrapper(config: Dict[str, Any]) -> bool:
    """Detect if the .mcp.json uses the Windows-only cmd /c wrapper."""
    mcp_servers = config.get("mcpServers", {})
    for server_name, server_config in mcp_servers.items():
        command = server_config.get("command", "")
        args = server_config.get("args", [])
        if command == "cmd" and args and "/c" in args:
            return True
        if command == "cmd" and any(str(arg).startswith("/c") for arg in args):
            return True
    return False


def normalize_command_for_platform(config: Dict[str, Any]) -> Dict[str, Any]:
    """Rewrite the .mcp.json command/args to be platform-appropriate.

    Returns a NEW dict; does not mutate the input.
    """
    # Deep copy to avoid mutating the original
    config = copy.deepcopy(config)
    mcp_servers = config.get("mcpServers", {})

    for server_name, server_config in mcp_servers.items():
        command = server_config.get("command", "")
        args = server_config.get("args", [])

        if command == "cmd" and args:
            has_c_marker = False
            uvx_idx = None
            for i, arg in enumerate(args):
                if str(arg) == "/c" or (isinstance(arg, str) and arg == "/c"):
                    has_c_marker = True
                    uvx_idx = i
                    break
                if isinstance(arg, str) and arg.startswith("/c "):
                    has_c_marker = True
                    uvx_idx = i
                    break

            if has_c_marker and uvx_idx is not None:
                new_args = args[:uvx_idx] + args[uvx_idx + 1:]
                server_config["command"] = UVX_COMMAND
                server_config["args"] = new_args

    return config


def platform_detect() -> str:
    """Detect the current platform for config normalization."""
    return sys.platform


def normalize_for_current_platform(config: Dict[str, Any]) -> Dict[str, Any]:
    """Full pipeline: detect Windows wrapper and rewrite if needed for current platform."""
    platform = platform_detect()
    has_windows_wrapper = detect_windows_wrapper(config)

    if platform.startswith("darwin") or platform.startswith("linux"):
        if has_windows_wrapper:
            config = normalize_command_for_platform(config)

    return config


def load_config(path: Path) -> Dict[str, Any]:
    """Load .mcp.json from the given path."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(path: Path, config: Dict[str, Any]) -> None:
    """Save .mcp.json to the given path."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
        f.write("\n")


def fix_mcp_config(path: Path, dry_run: bool = True) -> Tuple[bool, Dict[str, Any]]:
    """Fix an .mcp.json for the current platform.

    Returns (changed, new_config) tuple.
    If dry_run=True, the config is computed but not written to disk.
    If dry_run=False, the config is written to disk and changed reflects
    whether any modifications were made.
    """
    config = load_config(path)
    # Deep copy to avoid mutating the loaded config during comparison
    working = copy.deepcopy(config)
    working = normalize_for_current_platform(working)

    # Compare with original (which is also deep-copied for safety)
    original = copy.deepcopy(config)
    changed = working != original

    if dry_run:
        return changed, working
    else:
        if changed:
            save_config(path, working)
        return changed, working


def is_platform_normalized(config: Dict[str, Any]) -> bool:
    """Check if the config is already platform-appropriate.

    Returns True if the config does not have a Windows-only cmd /c wrapper
    on non-Windows platforms, or if it already has cmd /c on Windows.
    """
    platform = platform_detect()
    has_windows_wrapper = detect_windows_wrapper(config)

    if platform.startswith("darwin") or platform.startswith("linux"):
        # On macOS/Linux, normalized config should NOT have the Windows wrapper
        return not has_windows_wrapper
    elif platform.startswith("win"):
        # On Windows, normalized config SHOULD have the cmd /c wrapper
        return has_windows_wrapper
    return True
