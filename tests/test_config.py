"""Unit tests for orbit-observatory-145 config module."""

import json
import sys
import os
import tempfile
from pathlib import Path

# Add src to path - the package is orbit_observatory under src/
# The test is at tests/test_config.py, workspace root is one level up
workspace = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(workspace, 'src'))

from orbit_observatory.config import (
    detect_windows_wrapper,
    normalize_command_for_platform,
    platform_detect,
    normalize_for_current_platform,
    load_config,
    save_config,
    fix_mcp_config,
)


def test_detect_windows_wrapper_true():
    """Test detection of Windows cmd /c wrapper."""
    config = {
        "mcpServers": {
            "blender": {
                "command": "cmd",
                "args": ["/c", "uvx", "--python", "3.11", "blender-mcp"],
            }
        }
    }
    assert detect_windows_wrapper(config) is True


def test_detect_windows_wrapper_false():
    """Test detection when no Windows wrapper present."""
    config = {
        "mcpServers": {
            "blender": {
                "command": "uvx",
                "args": ["--python", "3.11", "blender-mcp"],
            }
        }
    }
    assert detect_windows_wrapper(config) is False


def test_detect_windows_wrapper_already_uvx():
    """Test detection when command is already uvx."""
    config = {
        "mcpServers": {
            "blender": {
                "command": "uvx",
                "args": ["--python", "3.11", "blender-mcp"],
            }
        }
    }
    assert detect_windows_wrapper(config) is False


def test_normalize_command_removes_c():
    """Test that normalize_command_for_platform removes /c marker."""
    config = {
        "mcpServers": {
            "blender": {
                "command": "cmd",
                "args": ["/c", "uvx", "--python", "3.11", "blender-mcp"],
            }
        }
    }
    result = normalize_command_for_platform(config)
    assert result["mcpServers"]["blender"]["command"] == "uvx"
    assert "uvx" in result["mcpServers"]["blender"]["args"]
    assert "/c" not in result["mcpServers"]["blender"]["args"]


def test_normalize_preserves_other_args():
    """Test that other args after /c are preserved."""
    config = {
        "mcpServers": {
            "blender": {
                "command": "cmd",
                "args": ["/c", "uvx", "--python", "3.11", "blender-mcp", "--flag"],
            }
        }
    }
    result = normalize_command_for_platform(config)
    assert result["mcpServers"]["blender"]["command"] == "uvx"
    args = result["mcpServers"]["blender"]["args"]
    assert "--python" in args
    assert "3.11" in args
    assert "--flag" in args


def test_platform_detect_posix():
    """Test platform detection returns posix on Linux/macOS."""
    result = platform_detect()
    assert result in ("linux", "darwin", "posix")


def test_normalize_no_change_when_already_correct():
    """Test that normalization doesn't change already-correct config."""
    config = {
        "mcpServers": {
            "blender": {
                "command": "uvx",
                "args": ["--python", "3.11", "blender-mcp"],
            }
        }
    }
    result = normalize_for_current_platform(config)
    assert result == config


def test_fix_mcp_config_dry_run():
    """Test dry-run mode doesn't modify file."""
    config_data = {
        "mcpServers": {
            "blender": {
                "command": "cmd",
                "args": ["/c", "uvx", "--python", "3.11", "blender-mcp"],
            }
        }
    }
    with tempfile.NamedTemporaryFile(mode="w", suffix=".mcp.json", delete=False) as f:
        json.dump(config_data, f)
        tmp_path = f.name
    
    try:
        changed, new_config = fix_mcp_config(Path(tmp_path), dry_run=True)
        assert changed is True
        
        with open(tmp_path, "r") as f:
            original_still_has_cmd = json.load(f)
        assert original_still_has_cmd["mcpServers"]["blender"]["command"] == "cmd"
    finally:
        os.unlink(tmp_path)


def test_fix_mcp_config_execute():
    """Test execute mode actually writes changes."""
    config_data = {
        "mcpServers": {
            "blender": {
                "command": "cmd",
                "args": ["/c", "uvx", "--python", "3.11", "blender-mcp"],
            }
        }
    }
    with tempfile.NamedTemporaryFile(mode="w", suffix=".mcp.json", delete=False) as f:
        json.dump(config_data, f)
        tmp_path = f.name
    
    try:
        changed, new_config = fix_mcp_config(Path(tmp_path), dry_run=False)
        assert changed is True
        
        with open(tmp_path, "r") as f:
            saved = json.load(f)
        assert saved["mcpServers"]["blender"]["command"] == "uvx"
    finally:
        os.unlink(tmp_path)


def test_multiple_servers():
    """Test handling of multiple mcpServers entries."""
    config = {
        "mcpServers": {
            "blender": {
                "command": "cmd",
                "args": ["/c", "uvx", "--python", "3.11", "blender-mcp"],
            },
            "blender-director": {
                "command": "cmd",
                "args": ["/c", "uvx", "--python", "3.11", "blender-director-mcp"],
            }
        }
    }
    result = normalize_command_for_platform(config)
    assert result["mcpServers"]["blender"]["command"] == "uvx"
    assert result["mcpServers"]["blender-director"]["command"] == "uvx"


def test_is_platform_normalized_windows_wrapper_on_linux():
    """Test that config with Windows wrapper is not normalized on Linux."""
    config = {
        "mcpServers": {
            "blender": {
                "command": "cmd",
                "args": ["/c", "uvx", "--python", "3.11", "blender-mcp"],
            }
        }
    }
    from orbit_observatory.config import is_platform_normalized
    result = is_platform_normalized(config)
    assert result is False, f"Expected False (has Windows wrapper on Linux), got {result}"


def test_is_platform_normalized_already_uvx_on_linux():
    """Test that config without Windows wrapper is normalized on Linux."""
    config = {
        "mcpServers": {
            "blender": {
                "command": "uvx",
                "args": ["--python", "3.11", "blender-mcp"],
            }
        }
    }
    from orbit_observatory.config import is_platform_normalized
    result = is_platform_normalized(config)
    assert result is True, f"Expected True (no Windows wrapper on Linux), got {result}"


def test_is_platform_normalized_windows_wrapper_on_windows_mock():
    """Test that config with Windows wrapper is normalized on Windows (mocked)."""
    import sys
    # Save original platform
    original_platform = sys.platform
    try:
        # Mock platform to Windows
        import unittest.mock as mock
        with mock.patch("sys.platform", "win32"):
            config = {
                "mcpServers": {
                    "blender": {
                        "command": "cmd",
                        "args": ["/c", "uvx", "--python", "3.11", "blender-mcp"],
                    }
                }
            }
            from orbit_observatory.config import is_platform_normalized
            result = is_platform_normalized(config)
            assert result is True, f"Expected True (has Windows wrapper on Windows), got {result}"
    finally:
        # Restore original platform (not strictly needed for process exit)
        pass
