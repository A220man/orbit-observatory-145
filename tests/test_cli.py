"""Integration tests for orbit-observatory-145 CLI.

Uses a temp script approach to properly set sys.path for the orbit_observatory module.
"""
import json
import subprocess
import sys
import os
import tempfile

workspace = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_cli(args, cwd=workspace):
    """Run the CLI command with proper sys.path and arg passing."""
    # Create a runner script that sets up path and calls main
    runner_script = os.path.join(tempfile.mkdtemp(), "run_router.py")
    # The script sets up path then parses its own args from sys.argv
    script_content = f"""
import sys
import os
sys.path.insert(0, '{workspace}/src')
from orbit_observatory.cli import main
"""
    with open(runner_script, "w") as f:
        f.write(script_content)
    
    # Build the command: python runner_script.py [arg1 arg2 ...]
    # The runner script's sys.argv will be [runner_script.py] + args
    cmd = [sys.executable, runner_script] + args
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=cwd,
    )
    return result


def test_cli_dry_run_detects_wrapper():
    """CLI dry-run should detect Windows wrapper and show changes."""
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
        result = run_cli(["fix-mcp-config", tmp_path, "--dry-run"])
        assert result.returncode == 0, f"CLI failed: {result.stderr}\nstdout: {result.stdout}"
        assert "would be updated" in result.stdout, f"Expected update message in stdout, got: {result.stdout}"
        assert "Dry-run" in result.stdout
    finally:
        os.unlink(tmp_path)


def test_cli_execute_applies_change():
    """CLI --execute should apply the changes to the file."""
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
        result = run_cli(["fix-mcp-config", tmp_path, "--execute"])
        assert result.returncode == 0, f"CLI failed: {result.stderr}"
        # Verify file was modified
        with open(tmp_path, "r") as f:
            saved = json.load(f)
        assert saved["mcpServers"]["blender"]["command"] == "uvx"
        assert "/c" not in saved["mcpServers"]["blender"]["args"]
    finally:
        os.unlink(tmp_path)


def test_cli_no_wrapper_no_changes():
    """CLI should report no changes when no Windows wrapper present."""
    config_data = {
        "mcpServers": {
            "blender": {
                "command": "uvx",
                "args": ["--python", "3.11", "blender-mcp"],
            }
        }
    }
    with tempfile.NamedTemporaryFile(mode="w", suffix=".mcp.json", delete=False) as f:
        json.dump(config_data, f)
        tmp_path = f.name
    
    try:
        result = run_cli(["fix-mcp-config", tmp_path, "--dry-run"])
        assert result.returncode == 0
        assert "no platform-inappropriate" in result.stdout.lower() or "not detected" in result.stdout.lower()
    finally:
        os.unlink(tmp_path)


def test_cli_file_not_found():
    """CLI should error on non-existent file."""
    result = run_cli(["fix-mcp-config", "/nonexistent/path.mcp.json", "--dry-run"])
    assert result.returncode != 0
    assert "not found" in result.stderr.lower()
