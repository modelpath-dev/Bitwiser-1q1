#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
.venv/bin/python - <<'PY'
from pathlib import Path
import psutil
root = Path.cwd()
f = root/'.local-pilot/launcher.pid'
if not f.exists():
    print('Local pilot is not running.');raise SystemExit(0)
try:
    p = psutil.Process(int(f.read_text()))
    args = p.cmdline()
    owns_script = str(root/'local_pilot.py') in args or (p.cwd() == str(root) and 'local_pilot.py' in args)
    if not owns_script:
        raise SystemExit('PID no longer belongs to this pilot; refusing to stop it.')
    p.terminate()
    print('Stopping BitWiser local pilot and both model servers.')
except psutil.NoSuchProcess:
    f.unlink(missing_ok=True)
    print('Local pilot already stopped.')
PY
