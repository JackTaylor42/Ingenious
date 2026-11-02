#!/usr/bin/env bash
set -euo pipefail

# Activation and settings must precede process setup.
backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$backend_dir/bin/source.sh" "$@"

# One process owns the user guard and the PID used by stop.sh.
pid_file="$backend_dir/.backend.pid"
if [[ -f "$pid_file" ]]; then
    read -r backend_pid < "$pid_file"
    if kill -0 "$backend_pid" 2>/dev/null; then
        # An existing server must close before another process claims its guard.
        printf '%s\n' 'Backend is already running.' >&2
        exit 1
    fi
fi
# exec preserves this PID; an unclean exit can leave a stale PID file.
printf '%s\n' "$$" > "$pid_file"
cd -- "$backend_dir"
exec python -m uvicorn main:app --host 127.0.0.1 --port 8000 --workers 1
