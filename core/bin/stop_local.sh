#!/usr/bin/env bash
set -euo pipefail

backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$backend_dir/bin/source.sh" "$@"
pid_file="$backend_dir/.backend.pid"
if [[ ! -f "$pid_file" ]]; then
    printf '%s\n' 'Local backend is not running.'
    exit 0
fi

read -r backend_pid < "$pid_file"
if [[ ! "$backend_pid" =~ ^[1-9][0-9]*$ ]]; then
    printf '%s\n' 'Local backend PID file is invalid.' >&2
    exit 1
fi
# Known limitation: after an unclean exit, a reused OS PID can identify another process.
if kill -0 "$backend_pid" 2>/dev/null; then
    kill -TERM "$backend_pid"
    while kill -0 "$backend_pid" 2>/dev/null; do
        sleep 0.1
    done
fi
rm -f -- "$pid_file"
printf '%s\n' 'Local backend stopped.'
