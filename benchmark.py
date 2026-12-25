"""Measure client-observed TTFT and completed tool calls against BitWiser.

Cases contain full OpenAI messages/tools plus expected_tool or expect_no_tools.
Token rates do not substitute for TTFT. This runner never executes emitted tools.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import time
from urllib.request import Request, urlopen


def consume_sse(lines, started, clock=time.perf_counter, on_delta=None):
    first_content = first_tool = tool_complete = None
    content, calls, usage, timings = '', {}, {}, {}
    finish = None
    done = False
    for raw in lines:
        line = raw.decode() if isinstance(raw, bytes) else raw
        if not line.startswith('data:'):
            continue
        data = line[5:].strip()
        if data == '[DONE]':
            done = True
            break
        item = json.loads(data)
        if item.get('error'):
            raise ValueError('Server returned a streaming error')
        usage = item.get('usage') or usage
        timings = item.get('timings') or timings
        for choice in item.get('choices', []):
            now = (clock() - started) * 1000
            delta = choice.get('delta', {})
            if delta.get('content'):
                if first_content is None:
                    first_content = now
                content += delta['content']
            for call in delta.get('tool_calls') or []:
                fn = call.get('function') or {}
                # Role-only and empty tool announcements are not first tokens.
                if fn.get('name') or fn.get('arguments'):
                    if first_tool is None:
                        first_tool = now
                current = calls.setdefault(call.get('index', 0), {'name': '', 'arguments': ''})
                current['name'] += fn.get('name', '')
                current['arguments'] += fn.get('arguments', '')
            if on_delta is not None:
                on_delta(delta)
            if choice.get('finish_reason'):
                finish = choice['finish_reason']
                if calls:
                    tool_complete = now
    if not done or finish is None:
        raise ValueError('Incomplete SSE response')
    parsed = []
    for call in calls.values():
        parsed.append({'name': call['name'], 'arguments': json.loads(call['arguments'])})
    first = [x for x in (first_content, first_tool) if x is not None]
    return {'ttft_ms': min(first) if first else None, 'first_content_ms': first_content,
            'first_tool_delta_ms': first_tool, 'tool_complete_ms': tool_complete,
            'total_ms': (clock() - started) * 1000, 'content': content,
            'tool_calls': parsed, 'finish_reason': finish, 'usage': usage, 'timings': timings}


def check_expectation(case, result):
    if result['finish_reason'] == 'length':
        return False
    if case.get('expected_tool') is not None:
        return result['tool_calls'] == [case['expected_tool']]
    if case.get('expect_no_tools'):
        return not result['tool_calls'] and bool(result['content'].strip())
    return None  # Do not silently call unchecked output a quality pass.


def run_case(case, base_url, model, key, cache_prompt, timeout):
    payload = {'model': model, 'temperature': 0, 'max_tokens': 256,
               'messages': case['messages'], 'tools': case.get('tools', []),
               'stream': True, 'stream_options': {'include_usage': True},
               'cache_prompt': cache_prompt, 'chat_template_kwargs': {'enable_thinking': False}}
    headers = {'Content-Type': 'application/json'}
    if key:
        headers['Authorization'] = 'Bearer ' + key
    request = Request(base_url.rstrip('/') + '/chat/completions',
                      data=json.dumps(payload).encode(), headers=headers)
    started = time.perf_counter()
    try:
        with urlopen(request, timeout=timeout) as response:
            result = consume_sse(response, started)
        result.update(case_id=case['id'], passed=check_expectation(case, result))
        return result
    except Exception as exc:
        # Never record request headers/credentials or full HTTP error bodies.
        return {'case_id': case['id'], 'passed': False, 'error_type': type(exc).__name__}


def percentile(values, p):
    values = sorted(x for x in values if x is not None)
    return values[max(0, math.ceil(len(values) * p) - 1)] if values else None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base-url', default='http://127.0.0.1:8080/v1')
    p.add_argument('--model', default='bitwiser-qwen35-4b')
    p.add_argument('--api-key-file', type=Path)
    p.add_argument('--cases', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--repeats', type=int, default=1)
    p.add_argument('--concurrency', type=int, default=1)
    p.add_argument('--cache-prompt', action='store_true', help='Allow server prompt reuse; report separately from cold runs')
    p.add_argument('--timeout', type=float, default=60)
    args = p.parse_args()
    if args.repeats < 1 or args.concurrency < 1:
        p.error('repeats and concurrency must be positive')
    cases = json.loads(args.cases.read_text())
    key = args.api_key_file.read_text().strip() if args.api_key_file else None
    work = cases * args.repeats
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        results = list(pool.map(lambda case: run_case(case, args.base_url, args.model, key,
                                                    args.cache_prompt, args.timeout), work))
    measured = [r for r in results if 'ttft_ms' in r and r['ttft_ms'] is not None]
    summary = {'requests': len(results), 'completed_with_tokens': len(measured),
               'checks_passed': sum(r['passed'] is True for r in results),
               'checks_failed': sum(r['passed'] is False for r in results),
               'unchecked': sum(r['passed'] is None for r in results),
               'concurrency': args.concurrency, 'cache_prompt': args.cache_prompt,
               'ttft_p50_ms': percentile([r['ttft_ms'] for r in measured], .50),
               'ttft_p95_ms': percentile([r['ttft_ms'] for r in measured], .95),
               'tool_complete_p95_ms': percentile([r.get('tool_complete_ms') for r in results], .95),
               'requests_under_200ms': sum(r['ttft_ms'] < 200 for r in measured)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({'summary': summary, 'results': results}, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
