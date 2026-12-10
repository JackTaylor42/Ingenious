#!/usr/bin/env bash
set -euo pipefail

backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
local_http=false
if [[ "${1:-}" == --local ]]; then
    local_http=true
    shift
fi

source "$backend_dir/bin/source.sh" "$@"
cd "$backend_dir"
settings=utils/common/settings.py
arguments=(main:app --interface asgi --workers 1 --http auto)
if [[ "$local_http" == true ]]; then
    port="$(python "$settings" LOCAL_PORT)"
    arguments+=(--host 127.0.0.1 --port "$port")
else
    port="$(python "$settings" HTTPS_PORT)"
    certificate="$(python "$settings" TLS_CERTIFICATE)"
    private_key="$(python "$settings" TLS_PRIVATE_KEY)"
    arguments+=(--host 0.0.0.0 --port "$port" --ssl-certificate "$certificate" --ssl-keyfile "$private_key")
fi
exec python -m granian "${arguments[@]}"
