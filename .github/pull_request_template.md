<!-- Choose stage as the base branch. Use synthetic prompts and tiny fixtures. Omit model weights, local paths, private prompts and raw scanner output. -->

## What changed and why

<!-- Link the issue and describe what a user will notice. -->

## How I checked it

<!-- Include commands and results. Mention anything you could not run. Run web commands from the repository root with Node 22.18+ (format tests import TypeScript directly). The tests check formatting helpers and rendered file-size comparisons. The build checks TypeScript and creates production assets. -->

- [ ] I ran `python3 -m unittest discover -s tests -v` or explained why I couldn't.
- [ ] For web changes I ran `npm --prefix web ci`, `npm --prefix web test`, and `npm --prefix web run build` (Node 22.18+).
- [ ] I updated affected examples and used synthetic data.
