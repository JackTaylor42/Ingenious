#!/usr/bin/env bash
set -euo pipefail

# Activation and settings must precede process setup.
backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
source "$backend_dir/bin/source.sh" "$@"

# One process owns the user guard and the PID used by stop.sh.
# An existing server must close before another process claims its guard.
if [[ "${SYSTEMD_EXEC_PID:-}" != "$$" ]]; then
    if (( $# )); then
        printf '%s\n' 'Configure the service environment file in ingenious.service.' >&2
        exit 1
    fi
    exec sudo -n systemctl start ingenious.service
fi
# DEPRECATED: exec preserves this PID; an unclean exit can leave a stale PID file.
cd -- "$backend_dir"
exec python -m granian main:app --interface asgi --host 0.0.0.0 --port 443 \
    --workers 1 --http auto --access-log \
    --ssl-certificate "$backend_dir/../core.crt" --ssl-keyfile "$backend_dir/../core.key"
