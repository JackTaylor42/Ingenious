#!/usr/bin/env bash
set -euo pipefail

backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$backend_dir/bin/source.sh" "$@"

# One local process must own the in-memory chat guard.
pid_file="$backend_dir/.backend.pid"
if [[ -f "$pid_file" ]]; then
    read -r backend_pid < "$pid_file"
    if [[ "$backend_pid" =~ ^[1-9][0-9]*$ ]] && kill -0 "$backend_pid" 2>/dev/null; then
        printf '%s\n' 'Local backend is already running.' >&2
        exit 1
    fi
fi

# exec keeps the recorded PID attached to the Granian supervisor.
printf '%s\n' "$$" > "$pid_file"
cd -- "$backend_dir"
# Open test streams must not keep local shutdown waiting indefinitely.
exec python -m granian main:app --interface asgi --host 127.0.0.1 --port 8000 \
    --workers 1 --http auto --access-log --workers-kill-timeout 3
