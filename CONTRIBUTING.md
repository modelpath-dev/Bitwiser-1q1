# Contributing to BitWiser

[Unassigned first issues](https://github.com/modelpath-dev/Bitwiser-1q1/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22good%20first%20issue%22) · [More ways to help](https://github.com/modelpath-dev/Bitwiser-1q1/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22help%20wanted%22) · [Ask a question](https://github.com/modelpath-dev/Bitwiser-1q1/discussions)

You can run the Python tests on a CPU with only Python 3.11. You won't need llama.cpp, a GPU or model weights.

If you’ve found BitWiser useful, you can also [star the repository](https://github.com/modelpath-dev/Bitwiser-1q1) to help others find it.

## Pick a task

Read the issue and the most recent comments. Leave a short note describing what you plan to check. If someone already has a fix in progress, offer a test case or pick another issue.

A useful contribution can be as small as a tiny GGUF header that reproduces a scanner bug or an example of a prompt template mismatch. For a larger change, discuss the behavior first.

## Start from stage

[Fork the repository](https://github.com/modelpath-dev/Bitwiser-1q1/fork). In the commands below, replace `YOUR_USERNAME` with your GitHub login. This also works if your fork only copied `main`.

```sh
git clone https://github.com/YOUR_USERNAME/Bitwiser-1q1.git
cd Bitwiser-1q1
git remote add upstream https://github.com/modelpath-dev/Bitwiser-1q1.git
git fetch upstream stage
git switch -c my-fix upstream/stage
python3 -m examples.scan_demo
python3 -m unittest discover -s tests -v
```

If you already have a clone, check `git remote -v` and reuse your existing upstream remote.

## Where to start

| Change | Source | First check |
| --- | --- | --- |
| File discovery and GGUF metadata | [scanner.py](scanner.py) | [Scanner tests](tests/test_scanner.py) |
| Chat templates | [prompts.py](prompts.py) | [Prompt tests](tests/test_prompts.py) |
| Model picker | [ModelPicker.tsx](web/src/components/ModelPicker.tsx) | [Formatting helpers](web/src/lib/format.ts), web tests, and the web build |
| Compression and decoding | [compressor.py](compressor.py) and [inference.py](inference.py) | [Measurement guide](docs/comparing-models.md) |
| API events | [server.py](server.py) | [Web client](web/src/lib/api.ts) |

For UI changes, use Node.js 22.18 or newer and npm from the repository root. The format tests import TypeScript directly.

```sh
npm --prefix web ci
npm --prefix web test
npm --prefix web run build
```

The tests check the formatting helpers and rendered file-size comparisons. The build checks TypeScript and creates the production assets. No model files, inference service, or GPU are needed. For manual testing, follow the [local app setup](README.md#install). If you change setup, run `bash -n setup.sh`. Describe the backend you actually tested.

## Open your pull request

1. Keep the change focused. For a bug, add a test that fails before the fix and passes afterwards.
2. Run the tests above, update any affected example and inspect `git diff` and `git status` for private files.
3. Commit your changes and push your branch with `git push -u origin my-fix`.
4. On GitHub choose **Bitwiser-1q1 → stage** as the base. Link the issue, summarize the result and list what you tested. Maintainers promote reviewed changes to `main` separately.

Use synthetic prompts and tiny fixtures. Omit model weights, local paths, private prompts and raw scanner output. Submit only work you can share under the [MIT license](LICENSE). See the [code of conduct](CODE_OF_CONDUCT.md) and [private reporting instructions](SECURITY.md).
