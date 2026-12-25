# Local Qwen3.5-4B: 4-bit and 1-bit

The local pilot uses BitWiser and Metal on Apple Silicon. It serves both
quantized text models on loopback; no AWS service or real hotel tool is called.

## Prepare once

```bash
./setup.sh
cd web && npm ci && npm run build && cd ..
```

Download `Qwen3.5-4B-BF16.gguf` from the pinned conversion revision documented in
[qwen-stage-pilot.md](qwen-stage-pilot.md) into `~/Models/`. The source's SHA-256 is
`9e6e2841a75f503ccb330831832fd7861266e187e0dbf149a954219ccb8c197a`.
This GGUF contains the text decoder; its separate mmproj is not needed.

Create **both** variants from BF16 using BitWiser, not by requantizing Q4:

```bash
.venv/bin/python compressor.py Qwen3.5-4B-BF16.gguf --target Q4_K_M
.venv/bin/python compressor.py Qwen3.5-4B-BF16.gguf --target IQ1_S
```

## Start

```bash
.venv/bin/python local_pilot.py
```

On macOS you can also double-click `start-local.command`; use `stop-local.command`
to stop the owned launcher and release both models.

Open http://127.0.0.1:8000. The comparison tab offers separate runs or sequential
runs of both models, an editable system prompt, example tool requests, and a
prompt-cache toggle. Each run starts a fresh conversation. The two optional
hotel tools are exposed to the models but **never executed**. The output shows
structured function names/arguments for inspection.

Both models remain resident. Q4 listens on `127.0.0.1:8081` and IQ1 on
`127.0.0.1:8082`; both expose `/v1/chat/completions`. The model alias is
`bitwiser-qwen35-4b`. Ctrl+C in the launcher stops all three processes. Logs are
in `.local-pilot/`. The launcher refuses occupied ports instead of killing an
unrelated process. Keep a single launcher running.

TTFT is measured by the local API bridge from request send to the first actual
text or tool fragment. The role-only SSE event is ignored. Time to a complete
tool call is separate. This does not include speech recognition or synthesis,
and is not an AWS or production voice-worker benchmark. Use sequential runs
for comparison; concurrent runs share the Mac's GPU. Repeated prompts can
reuse cache, so also test with the cache toggle disabled and realistic long
prompts. The resident servers each have an 8192-token context for this pilot.

For reproducible structural tool tests, run `benchmark.py` against ports 8081
and 8082 using `benchmarks/voice_tools.json`. Those cases are synthetic, not
customer logs. Valid tool JSON is only one part of quality validation: manually
check the chosen tool, values, missing-information behavior, and Hindi/Hinglish.
IQ1_S is a mixed tensor quantization scheme; the actual file's effective bits
per weight are not necessarily exactly one.

## Initial local validation (2026-12-01)

Apple M5, 24 GB unified memory, Metal; both models resident, sequential requests.
BF16 source checksum verified; generated Q4_K_M is 2.71 GB and IQ1_S is 1.36 GB.
The checked-in calibration corpus produced five 512-token chunks for the IQ1
importance matrix. No domain-specific calibration or fine-tuning was applied.

Six synthetic cases were run without prompt caching, then the same six cases
twice with caching enabled. Q4 passed every exact tool/structural check in both
runs. IQ1 failed every tool-required case, including empty and repetitive output.
Its no-tool structural passes are not evidence of useful answers: manual review
found degraded text there too. Do not use this IQ1 artifact for production agents.

This setup did not consistently reach 200 ms TTFT. Cache-enabled repeated prompts
are only a controlled smoke test, not a production cache-hit-rate or latency SLA.
The compression/UI work is functional; these results do not approve a cloud or
production rollout.
