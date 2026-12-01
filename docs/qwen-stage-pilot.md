# Qwen3.5-4B voice pilot through BitWiser

This path uses BitWiser's existing scanner/compressor and pinned llama.cpp. It
adds a resident OpenAI-compatible server instead of starting `llama-completion`
for each turn. The playground remains useful for comparing compression, but its
decode tokens/sec is not a measurement of client-observed TTFT.

## Build and prepare

On a dedicated CUDA host, run `BACKEND=cuda JOBS=2 ./setup.sh`. This now also builds
`llama-server`. Keep the pilot separate from production voice workers.

For this pilot, use the text-decoder GGUF from
https://huggingface.co/unsloth/Qwen3.5-4B-GGUF, pinned to revision
`e87f176479d0855a907a41277aca2f8ee7a09523`. This is a third-party conversion of
Qwen's weights. Download `Qwen3.5-4B-BF16.gguf` into `~/Models/`. Do not load an
`mmproj` file: this is a text LLM behind the existing STT/TTS pipeline.

Use BitWiser itself to prepare the Q4 baseline from the BF16 source:

```bash
.venv/bin/python scanner.py
.venv/bin/python compressor.py Qwen3.5-4B-BF16.gguf --target Q4_K_M
```

Then, separately, prepare the 1-bit candidate from the same original source:

```bash
.venv/bin/python compressor.py Qwen3.5-4B-BF16.gguf --target IQ1_S
```

IQ1_S invokes BitWiser's importance-matrix calibration. This has NOT yet been
validated for this model on the stage GPU. If the scanner or pinned runtime
rejects the model, stop and retain the error; do not remove the multimodal guard
or silently switch to another model. The checked-in generic calibration corpus
is only a baseline, not evidence of hotel/booking tool accuracy. A later
calibration corpus needs approved domain examples and a disjoint evaluation set.

## Serve continuously

```bash
.venv/bin/python serve.py \
  --model compressed/Qwen3.5-4B-BF16.Q4_K_M.gguf \
  --slots 1 --context-per-slot 8192
```

This binds localhost by default. For the private stage endpoint, set `--host` to
the private interface address and provide `--api-key-file /path/to/private/key`.
The key value is not passed on the command line. The security group must allow
port 8080 only from the stage voice worker; do not expose inference publicly.
The GPU instance needs working outbound access to fetch model/build dependencies.

The native model Jinja template receives messages, tool definitions and tool
results. Thinking is disabled. Clients use `/v1/chat/completions` with model alias
`bitwiser-qwen35-4b`. No prompt rewriting or per-turn model subprocess is involved.
Run the server under systemd when testing sustained concurrency. Reserve enough
GPU memory for the model, all slots, attention/KV state, and runtime workspaces.
The default is only an initial 8K-context pilot, not a production context limit.

## Measure honestly

```bash
.venv/bin/python benchmark.py \
  --cases benchmarks/voice_tools.json \
  --repeats 20 --concurrency 1 --output /tmp/qwen-cold.json

.venv/bin/python benchmark.py \
  --cases benchmarks/voice_tools.json --cache-prompt \
  --repeats 20 --concurrency 1 --output /tmp/qwen-reuse.json
```

The checked-in cases are **synthetic** Hindi/English tool-contract examples, not
OSVI production logs. They do not measure conversational quality. Pass a private
JSON file with approved real messages and tool schemas for the representative
replay; do not commit customer conversations. `expected_tool` verifies the exact
function and arguments, and `expect_no_tools` verifies that the response contains
text without a tool call. Results without an expectation are explicitly unchecked.
No returned tool is executed by the benchmark.

Measure from the stage voice worker (or an equivalent caller on its network), not
only localhost. Separate cold-prefix and reuse runs, first-call and subsequent
turns, and run at realistic concurrency. Repeated identical synthetic requests
can exaggerate cache reuse. Long prompts must fit the configured context; never
truncate them silently to achieve the latency target. Record input/cache tokens
and server timings where returned. The first request includes server warm-up.

Metrics: first actual content/tool fragment (not a role-only SSE event), first
spoken-text content, completion of tool-call generation, total request time,
structural tool checks, and errors. A tool fragment cannot be executed yet.
Errors and incomplete streams remain failures, not zero-latency successes.

Promotion requires representative p95 TTFT below 200 ms at the required
concurrency, acceptable no-tool and tool behavior, and human assessment of
Hindi/Hinglish responses. Do not equate perplexity, decode throughput or valid
JSON with correct business actions. A short synthetic pass is not approval to
replace production DeepSeek.

## Current execution status (2026-12-01)

AWS permitted the launch dry run. Actual Mumbai launches returned
`InsufficientInstanceCapacity` for G6.2xlarge in 1a/1b, G5.2xlarge in 1a/1b,
G6e.xlarge in 1a/1b, and G6.xlarge in 1b. Temporary security groups were removed;
no GPU was launched. Local Apple M5 measurements are now documented in [local-pilot.md](local-pilot.md);
there are still no AWS inference/TTFT measurements.
The planned temporary host has a four-hour automatic stop timer; stopped disks
still incur storage charges and should be removed after the pilot.

The requested Hyderabad fallback (`ap-south-2`) is `not-opted-in` on the AWS
account. Enabling it was denied because the current identity lacks
`account:EnableRegion`. An account administrator must enable that region before
its GPU offerings, quotas, capacity, and network can be checked. Nothing has
been provisioned there. A Hyderabad run must include a Mumbai-origin caller so
its TTFT includes the additional network trip.
