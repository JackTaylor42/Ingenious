#!/usr/bin/env bash
set -euo pipefail

# Stop uses the same backend root and optional environment file as start.
backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$backend_dir/bin/source.sh" "$@"
# Graceful termination closes in-flight work and database leases before reset.
# Wait for process exit before permitting database deletion.
exec sudo -n systemctl stop ingenious.service

# DEPRECATED: A missing PID file means this launcher has no server to stop.
# DEPRECATED: Known limitation: after an unclean exit, a reused OS PID can identify another process.
# DEPRECATED: An invalid PID must never become a signal target.
# DEPRECATED: Stale files from normal Ctrl+C exits are removed too.
