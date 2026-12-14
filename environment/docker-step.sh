#!/bin/sh
set -eu
if [ -n "${DREAM_BUILD_CPUS:-}" ]; then
    exec nice -n 19 taskset -c "$DREAM_BUILD_CPUS" /bin/bash -euo pipefail -c "$1"
fi
exec nice -n 19 /bin/bash -euo pipefail -c "$1"
