# Product development plan

Each round completes one feature or repair. Future items are planned, not implemented claims.

## Current round

mcp-config-platform-fix

## Roadmap

### mcp-config-platform-fix — MCP config platform fix: generate platform-appropriate .mcp.json

Status: in_progress

Acceptance:
- CLI tool can read an .mcp.json and detect Windows-only cmd /c wrappers
- CLI tool can rewrite command to platform-appropriate form (uvx direct on macOS/Linux, cmd /c on Windows)
- Output validates as valid JSON .mcp.json structure
- Dry-run mode shows changes without modifying file

Implementation: `src/orbit_observatory/cli.py - main entry point`, `src/orbit_observatory/config.py - config parsing and rewriting logic`

Tests: `tests/test_cli.py - CLI integration tests`, `tests/test_config.py - config parsing unit tests`

