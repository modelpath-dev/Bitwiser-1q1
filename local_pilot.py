"""Start the local BitWiser web app and both resident Qwen models. Ctrl+C stops all."""
from pathlib import Path
import signal
import os
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent

def main():
    models = [('q4', 8081, ROOT/'compressed/Qwen3.5-4B-BF16.Q4_K_M.gguf'),
              ('iq1', 8082, ROOT/'compressed/Qwen3.5-4B-BF16.IQ1_S.gguf')]
    for _, _, path in models:
        if not path.is_file():
            raise SystemExit(f'Missing model: {path}. See docs/local-pilot.md.')
    if not (ROOT/'web/dist/index.html').is_file():
        raise SystemExit('Build the UI first: cd web && npm ci && npm run build')
    for port in (8000, 8081, 8082):
        with socket.socket() as sock:
            if sock.connect_ex(('127.0.0.1', port)) == 0:
                raise SystemExit(f'Port {port} is already in use; stop the previous local pilot first.')
    logdir = ROOT/'.local-pilot';logdir.mkdir(exist_ok=True)
    pidfile = logdir/'launcher.pid'
    pidfile.write_text(str(os.getpid()))
    children, logs = [], []
    def stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        for name, port, path in models:
            log = (logdir/f'{name}.log').open('a');logs.append(log)
            proc = subprocess.Popen([sys.executable, str(ROOT/'serve.py'), '--model', str(path),
                                     '--port', str(port), '--slots', '1', '--context-per-slot', '8192'],
                                    cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            children.append(proc)
            for _ in range(120):
                if proc.poll() is not None:
                    raise RuntimeError(f'{name} server exited; see {logdir/name}.log')
                try:
                    with urlopen(f'http://127.0.0.1:{port}/health', timeout=1) as r:
                        if r.status == 200:break
                except Exception:pass
                time.sleep(1)
            else:raise RuntimeError(f'{name} server did not become ready; see its log')
        log = (logdir/'web.log').open('a');logs.append(log)
        children.append(subprocess.Popen([sys.executable, str(ROOT/'server.py')], cwd=ROOT,
                                        stdout=log, stderr=subprocess.STDOUT))
        print('BitWiser local pilot: http://127.0.0.1:8000 — Ctrl+C to stop all servers', flush=True)
        while all(p.poll() is None for p in children):
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for proc in children:
            if proc.poll() is None:proc.terminate()
        for proc in children:
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
        for log in logs:log.close()
        pidfile.unlink(missing_ok=True)

if __name__ == '__main__':main()
