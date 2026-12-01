#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
exec .venv/bin/python "$PWD/local_pilot.py"
