#!/usr/bin/env bash

if [ -n "${BASH_VERSION:-}" ]; then
    backend_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
elif [ -n "${ZSH_VERSION:-}" ]; then
    backend_dir="$(cd -- "$(dirname -- "${(%):-%N}")/.." && pwd)"
else
    printf '%s\n' 'Source this file from Bash or Zsh.' >&2
    return 1
fi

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
