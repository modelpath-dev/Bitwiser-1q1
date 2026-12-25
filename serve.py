"""Persistent BitWiser OpenAI-compatible inference using the pinned llama.cpp.

Uses the GGUF's native Jinja chat template, including tool definitions and results.
Unlike the side-by-side playground, model weights and server slots stay resident.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERVER_BIN = ROOT / 'vendor/llama.cpp/build/bin/llama-server'


def command(model: Path, *, host: str = '127.0.0.1', port: int = 8080,
            slots: int = 1, context_per_slot: int = 8192,
            api_key_file: Path | None = None) -> list[str]:
    if slots < 1 or context_per_slot < 512:
        raise ValueError('slots must be positive and context per slot at least 512')
    if not model.is_file():
        raise ValueError(f'Model file not found: {model}')
    if host not in ('127.0.0.1', 'localhost', '::1') and api_key_file is None:
        raise ValueError('A non-loopback listener requires --api-key-file')
    if api_key_file is not None:
        keys = api_key_file.read_text().splitlines() if api_key_file.is_file() else []
        if not any(line.strip() and not line.lstrip().startswith('#') for line in keys):
            raise ValueError('API key file must contain a key, not only comments')
    args = [str(SERVER_BIN), '-m', str(model.resolve()), '--alias', 'bitwiser-qwen35-4b',
            '--host', host, '--port', str(port), '-ngl', '99',
            '-c', str(context_per_slot * slots), '-np', str(slots),
            '--jinja', '--chat-template-kwargs', json.dumps({'enable_thinking': False}),
            '--reasoning-budget', '0', '--flash-attn', 'on']
    if api_key_file:
        args += ['--api-key-file', str(api_key_file.resolve())]
    return args


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=8080)
    parser.add_argument('--slots', type=int, default=1)
    parser.add_argument('--context-per-slot', type=int, default=8192)
    parser.add_argument('--api-key-file', type=Path)
    args = parser.parse_args()
    if not SERVER_BIN.is_file():
        parser.error('llama-server is missing; run ./setup.sh first')
    try:
        cmd = command(args.model, host=args.host, port=args.port, slots=args.slots,
                      context_per_slot=args.context_per_slot, api_key_file=args.api_key_file)
    except ValueError as exc:
        parser.error(str(exc))
    os.execv(cmd[0], cmd)


if __name__ == '__main__':
    main()
