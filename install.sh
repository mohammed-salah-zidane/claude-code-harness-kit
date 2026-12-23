#!/bin/sh
# Installs the Claude Code harness kit. `./install.sh --help` lists the options.
command -v python3 >/dev/null || { echo "python3 is required." >&2; exit 1; }
exec python3 "$(cd "$(dirname "$0")" && pwd)/scripts/install.py" "$@"
