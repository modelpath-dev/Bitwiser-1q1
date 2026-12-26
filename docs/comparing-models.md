# Comparing a model with its IQ1_S copy

Choose a task where you can tell if an answer is wrong. File size, speed and answer quality can move in different directions.

## Start with a clean comparison

- Record the source model, revision, input quantization, operating system, CPU or GPU, memory and backend. Record the llama.cpp revision with `git -C vendor/llama.cpp rev-parse HEAD`.
- Prefer a high-precision source when possible. A Q4_K_M input has already lost information. It is a useful baseline if that is what you normally run.
- Use distinct model filenames. The [compressor](../compressor.py) reuses outputs and importance matrices by file stem. If you replace weights or edit the calibration text, move the corresponding old files out of `compressed/` before rebuilding. Preserve anything you need.
- Keep the user prompt, prompt template and token limit fixed. The [playground](../web/src/components/Playground.tsx) passes the original name and architecture to both runs. Inspect [the template rules](../prompts.py) when comparing manually.

## Try a prompt with an answer key

```text
Return a JSON object with exactly two fields, min and max.
Use the numbers [7, -3, 12, 7]. Output only the JSON object.
```

A correct answer parses as JSON, contains exactly those two keys, and assigns `-3` to `min` and `12` to `max`. Count a Markdown fence as a format error. Try several inputs, including a list of equal numbers and one containing only negative values.

## Measure one thing at a time

**Run both** starts two requests concurrently, so the models can compete for memory and compute. For timing, use each panel's run button separately. Do one warm-up, alternate the order and record at least three measured runs per side.

| Record | Source | IQ1_S |
| --- | --- | --- |
| File size in bytes | | |
| Median decode tokens/s | | |
| Median elapsed seconds | | |
| Valid JSON / attempts | | |
| Correct answers / attempts | | |
| Timeouts or errors | | |

Compute disk reduction as `100 × (1 − output bytes / input bytes)`. The example in the [compression screenshot](../images/img2.png) displays 4.07 GB and 1.50 GB, about 63% smaller. The UI divides by powers of 1024. The current “Disk space saved” card reports the byte difference and percentage reduction; “File size ratio” is input bytes divided by output bytes. These file-size figures do not measure runtime memory or decode speed. Measure memory and speed independently.

The [inference runner](../inference.py) reads decode timing from llama.cpp. Report missing measurements separately. A prompt trial says little about other tasks, and timing varies by backend and machine.

[Share a result on GitHub](https://github.com/modelpath-dev/Bitwiser-1q1/discussions). Include the setup, synthetic prompt and full results, including missed answers. Keep private prompts, model files and local paths out of the post.
