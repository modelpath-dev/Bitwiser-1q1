"""Loopback-only UI bridge for the resident 4-bit and 1-bit pilot servers."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path
import queue
import threading
import time
from typing import Literal
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from benchmark import consume_sse

ROOT = Path(__file__).resolve().parent
SERVERS = {'q4': 'http://127.0.0.1:8081', 'iq1': 'http://127.0.0.1:8082'}
EXAMPLE = json.loads((ROOT / 'benchmarks/voice_tools.json').read_text())[0]
router = APIRouter(prefix='/api/local-pilot')


def health(name):
    try:
        with urlopen(SERVERS[name] + '/health', timeout=2) as r:
            return r.status == 200
    except Exception:
        return False


@router.get('/status')
async def status():
    ready = await asyncio.gather(*(asyncio.to_thread(health, name) for name in SERVERS))
    return {'models': dict(zip(SERVERS, ready)), 'system_prompt': EXAMPLE['messages'][0]['content'],
            'tool_names': [t['function']['name'] for t in EXAMPLE['tools']]}


class ChatMessage(BaseModel):
    role: Literal['user', 'assistant']
    content: str = Field(max_length=30000)


class PilotRequest(BaseModel):
    variant: Literal['q4', 'iq1']
    messages: list[ChatMessage] = Field(min_length=1, max_length=50)
    system_prompt: str = Field(default=EXAMPLE['messages'][0]['content'], max_length=30000)
    tools_enabled: bool = True
    max_tokens: int = Field(default=256, ge=32, le=1024)
    cache_prompt: bool = True


@router.post('/chat')
async def chat(req: PilotRequest):
    if not await asyncio.to_thread(health, req.variant):
        raise HTTPException(503, 'This local model is not ready. Start local_pilot.py first.')
    q = queue.Queue()
    cancelled = threading.Event()
    responses = []
    done = object()
    payload = {'model': 'bitwiser-qwen35-4b', 'messages': [
        {'role': 'system', 'content': req.system_prompt},
        *[m.model_dump() for m in req.messages]],
        'temperature': 0, 'max_tokens': req.max_tokens, 'stream': True,
        'stream_options': {'include_usage': True}, 'cache_prompt': req.cache_prompt,
        'chat_template_kwargs': {'enable_thinking': False}}
    if req.tools_enabled:
        payload['tools'] = EXAMPLE['tools']

    def worker():
        def delta(part):
            if cancelled.is_set():
                raise InterruptedError('Client disconnected')
            if part.get('content'):
                q.put({'type': 'token', 'text': part['content']})
            if part.get('tool_calls'):
                q.put({'type': 'tool_delta', 'calls': part['tool_calls']})
        try:
            request = Request(SERVERS[req.variant] + '/v1/chat/completions',
                              data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
            start = time.perf_counter()
            with urlopen(request, timeout=90) as response:
                responses.append(response)
                result = consume_sse(response, start, on_delta=delta)
            q.put({'type': 'done', **result})
        except Exception as exc:
            if not cancelled.is_set():
                q.put({'type': 'error', 'message': f'{type(exc).__name__}: {exc}'})
        finally:
            q.put(done)

    threading.Thread(target=worker, daemon=True).start()

    async def stream():
        try:
            while True:
                item = await asyncio.to_thread(q.get)
                if item is done:
                    break
                yield 'data: ' + json.dumps(item) + '\n\n'
        finally:
            cancelled.set()
            # Never block the ASGI loop while another thread reads the socket.
            for response in responses:
                await asyncio.to_thread(response.close)

    return StreamingResponse(stream(), media_type='text/event-stream')
