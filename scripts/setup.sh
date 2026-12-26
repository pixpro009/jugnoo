#!/usr/bin/env bash
# Installs what Jugnoo needs into a private folder, .jugnoo-venv, in the current directory.
set -eu
HERE="$(cd "$(dirname "$0")/.." && pwd)"
python3 -m venv .jugnoo-venv
.jugnoo-venv/bin/pip install -q -r "$HERE/requirements.txt"
echo "Ready. Run scripts with: .jugnoo-venv/bin/python"
command -v php >/dev/null || echo "Note: PHP is only needed for the practice server and self-test."
