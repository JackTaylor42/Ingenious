#!/usr/bin/env bash
set -euo pipefail

# Stop uses the same backend root and optional environment file as start.
backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$backend_dir/bin/source.sh" "$@"
pid_file="$backend_dir/.backend.pid"
# A missing PID file means this launcher has no server to stop.
if [[ ! -f "$pid_file" ]]; then
    printf '%s\n' 'Backend is not running.'
    exit 0
fi
# Known limitation: after an unclean exit, a reused OS PID can identify another process.
read -r backend_pid < "$pid_file"
if [[ ! "$backend_pid" =~ ^[0-9]+$ ]]; then
    printf '%s\n' 'Backend PID file is invalid.' >&2
    exit 1  # An invalid PID must never become a signal target.
fi
# Graceful termination closes in-flight work and database leases before reset.
if kill -0 "$backend_pid" 2>/dev/null; then
    kill -TERM "$backend_pid"
    while kill -0 "$backend_pid" 2>/dev/null; do
        sleep 0.1  # Wait for process exit before permitting database deletion.
    done
fi
rm -f -- "$pid_file"  # Stale files from normal Ctrl+C exits are removed too.
printf '%s\n' 'Backend stopped.'
