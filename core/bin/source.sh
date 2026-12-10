#!/usr/bin/env bash

backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

source "$backend_dir/.venv/bin/activate" || return
if [[ $# -eq 0 ]]; then
    return 0
fi

# Allow an explicitly selected legacy environment file during migration.
env_file="$1"
if [[ "$env_file" != /* ]]; then
    env_file="$PWD/$env_file"
fi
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
