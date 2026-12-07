#!/usr/bin/env bash

backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

env_file="${1:-$backend_dir/.env}"
if [[ "$env_file" != /* ]]; then
    env_file="$PWD/$env_file"
fi

source "$backend_dir/.venv/bin/activate" || return
case "$-" in
    *a*) source "$env_file" ;;
    *)
        set -a
        source "$env_file"
        source_status=$?
        set +a
        return "$source_status"
        ;;
esac
