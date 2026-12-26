#!/usr/bin/env bash
# Local practice site with invented data. Only this machine can open it.
set -eu
PORT="${1:-8765}"
command -v php >/dev/null || { echo "PHP is missing. Mac: brew install php. Ubuntu: sudo apt install php-cli"; exit 1; }
cd "$(dirname "$0")/../assets/test-server"
echo "http://127.0.0.1:$PORT/search.php (Ctrl+C to stop)"
exec php -S "127.0.0.1:$PORT"
