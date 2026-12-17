#!/bin/zsh
set -eu
cd "${0:A:h}"
exec /usr/bin/arch -arm64 "$PWD/.venv/bin/python" -u play.py --menu "$@"
