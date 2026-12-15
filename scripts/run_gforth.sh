#!/bin/sh
set -eu
runtime=$(cd "$(dirname "$0")/.." && pwd)/.gforth
if [ -x "$runtime/gforth" ]; then
    export libccnameddir="$runtime/cache/"
    exec "$runtime/gforth" -i "$runtime/gforth.fi" -p "$runtime:~+:.:.." "$@"
fi
if command -v gforth >/dev/null && gforth -e 'require mini-oof2.fs bye' >/dev/null 2>&1; then
    exec gforth "$@"
fi
echo 'Нужен Gforth с mini-oof2.fs. Запустите bash scripts/setup_gforth.sh из корня проекта.' >&2
exit 1
