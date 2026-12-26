# BitWiser

[![Contributor checks](https://github.com/modelpath-dev/Bitwiser-1q1/actions/workflows/contributor-checks.yml/badge.svg?branch=main)](https://github.com/modelpath-dev/Bitwiser-1q1/actions/workflows/contributor-checks.yml) [![MIT license](https://img.shields.io/badge/license-MIT-287958)](LICENSE) [![Good first issues](https://img.shields.io/github/issues/modelpath-dev/Bitwiser-1q1/good%20first%20issue?label=good%20first%20issues&color=6753c4)](https://github.com/modelpath-dev/Bitwiser-1q1/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22good%20first%20issue%22) [![GitHub stars for BitWiser](https://img.shields.io/github/stars/modelpath-dev/Bitwiser-1q1?style=social)](https://github.com/modelpath-dev/Bitwiser-1q1)

[Try the demo](#try-the-demo) · [Install](#install) · [Find a first issue](https://github.com/modelpath-dev/Bitwiser-1q1/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22good%20first%20issue%22) · [Contribute](CONTRIBUTING.md) · [Discussions](https://github.com/modelpath-dev/Bitwiser-1q1/discussions)

**How much smaller can your local model get before its answers change?** BitWiser uses [llama.cpp](https://github.com/ggml-org/llama.cpp) to compress a text GGUF or Ollama model to IQ1_S. Run the same prompt against both versions in a local React playground.

![One Mistral 7B run, showing a 4.07 GB Q4_K_M input and a 1.50 GB IQ1_S file, about 63% smaller on disk.](docs/size-comparison.png)

These are the file sizes [shown in one run](images/img2.png). The ratio depends on the source weights. Re-quantizing can reduce quality, and a smaller file alone tells you little about speed. [How to compare the two runs](docs/comparing-models.md).

## Try the demo

Only Git and Python 3.11 are needed. Skip the native build and model downloads.

```sh
git clone https://github.com/modelpath-dev/Bitwiser-1q1.git
cd Bitwiser-1q1
python3 -m examples.scan_demo
```

```text
sample.gguf  Q4_K_M  57 bytes
```

The [scanner demo](examples/scan_demo.py) creates a tiny header, a text file and a folder with the same extension. Only the header makes it into the results. It has no weights and cannot run inference.

Try `python3 -m examples.prompt_demo` to see [why renaming a GGUF can change its chat template](https://github.com/modelpath-dev/Bitwiser-1q1/discussions/7).

> ⭐ **Found this project useful?** [Star BitWiser on GitHub](https://github.com/modelpath-dev/Bitwiser-1q1) to help more developers discover it.

## Install

To compress a model, use Apple Silicon or Linux with Python 3.11, Git, CMake, a C++ compiler, Node.js 22 and npm. Start with a trusted, text-only GGUF that fits in memory. Keep the original file.

| Platform | Build prerequisites | Default backend |
| --- | --- | --- |
| macOS on Apple Silicon | Xcode command line tools and `brew install cmake` | Metal |
| Debian or Ubuntu | `sudo apt install build-essential cmake python3-venv` | CUDA when `nvcc` is available, otherwise CPU |

From the cloned repository, run

```sh
./setup.sh
npm --prefix web ci
npm --prefix web run build
.venv/bin/python server.py
```

Open [127.0.0.1:8000](http://127.0.0.1:8000). Leave the terminal running. The [setup script](setup.sh) downloads and builds a pinned llama.cpp revision and creates a Python virtual environment. For a Linux CPU build use `BACKEND=cpu ./setup.sh`. Limit build memory with `JOBS=2 ./setup.sh`.

## Compare two answers

1. **Pick a model.** BitWiser scans `~/Models`, `~/Downloads` and local Ollama stores. Use distinct filenames. The [model picker](images/img1.png) flags unsupported multimodal models.
2. **Choose Shrink to 1-bit.** The app calibrates with [calibration.txt](calibration.txt), then writes a separate IQ1_S file and an importance matrix under `compressed/`. Existing outputs may be reused.
3. **Run both.** Enter a prompt you can grade, such as a small function with a known answer. Compare the answers and decode rates. For repeatable timing, run each side separately.

[![BitWiser playground displaying original and compressed replies with token counts, elapsed time and decode rates](docs/playground.jpg)](images/img3.png)

The screenshot illustrates the interface. Check the answers yourself. Decode tokens per second exclude loading and prompt processing. [Read the measurement guide](docs/comparing-models.md) for a reproducible test and a results template.

<details>
<summary>CLI, development server and troubleshooting</summary>

### CLI

```sh
.venv/bin/python scanner.py
.venv/bin/python compressor.py "library/mistral:7b"
```

Replace the example name with an exact `name` from the scanner. Its output includes local paths, so keep it private.

### Development

Run `.venv/bin/python server.py` from the repository root in one terminal and `npm --prefix web run dev` in another. Vite proxies `/api` to port 8000. Open the local URL printed by Vite.

- **No models listed** — check the extension, file access and `OLLAMA_MODELS`, then reload. The scanner checks the GGUF signature. Loading still requires valid weights.
- **Compression unavailable** — choose a supported text model. The compressor skips some already tiny formats and refuses models flagged as multimodal.
- **Build fails with CUDA 11.5 on Ubuntu 22.04** — install `g++-10` or select the CPU backend.
- **Unexpected output after changing models** — avoid reusing source filenames. Cached files are named after the source stem. See [the comparison guide](docs/comparing-models.md#start-with-a-clean-comparison).

</details>

## Contribute

Python contributors can test scanning and prompt formatting without a GPU. For TypeScript and React, the [contributor guide](CONTRIBUTING.md) covers the web build and where to start.

```sh
python3 -m unittest discover -s tests -v
```

[Pick an unassigned first issue](https://github.com/modelpath-dev/Bitwiser-1q1/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22good%20first%20issue%22), check the latest comments and leave a note before you start. Target `stage` with your PR.

[Report a bug](https://github.com/modelpath-dev/Bitwiser-1q1/issues/new/choose) · [Security](SECURITY.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [License and credits](NOTICE.md)
