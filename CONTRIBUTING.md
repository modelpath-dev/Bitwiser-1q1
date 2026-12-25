# Contributing to BitWiser

Pick an [unassigned starter issue](https://github.com/modelpath-dev/Bitwiser-1q1/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22good%20first%20issue%22) and leave a comment before starting. Check the latest replies in case someone just picked it up.

## Run the tests

Fork the repository. In a clone of your fork, start from the project's `stage` branch.

```sh
git remote add upstream https://github.com/modelpath-dev/Bitwiser-1q1.git
git fetch upstream
git switch -c my-fix upstream/stage
python3 -m unittest discover -s tests -v
```

If you already have an `upstream` remote, skip the first command. The tests use the Python standard library. CI runs them on Python 3.11.

The tests run without a GPU, a model download or a llama.cpp build. See `tests/test_scanner.py` for a tiny GGUF header fixture and `tests/test_prompts.py` for prompt formatting checks.

For UI changes, run `npm ci` and `npm run build` in `web/`. For a performance report, include the hardware, backend, quantization and how you measured it. Keep model weights, private prompts and local paths out of the PR.

## Open a pull request

Target `stage`. Describe what you saw and how you tested the change. For a bug fix, include a test that fails before the fix. Maintainers promote reviewed changes from `stage` to `main` in a separate PR.
