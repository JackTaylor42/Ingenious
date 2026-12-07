#!/usr/bin/env bash
set -euo pipefail

# Activation and settings must precede process setup.
source ./bin/source.sh

exec python -m granian main:app --interface asgi --host 0.0.0.0 --port 443 \
    --workers 1 --http auto \
    --ssl-certificate ../core.crt --ssl-keyfile ../core.key
