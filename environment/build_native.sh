#!/bin/sh
set -eu
cd "$(dirname "$0")/../dream/native"
exec make "$@"
