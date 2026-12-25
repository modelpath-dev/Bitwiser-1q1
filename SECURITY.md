# Security and privacy

[Report a vulnerability privately on GitHub](https://github.com/modelpath-dev/Bitwiser-1q1/security/advisories/new). Include the affected commit, your operating system, the impact and minimal steps using synthetic data. Keep sensitive details out of public issues and discussions.

For ordinary setup problems and incorrect results, [file a bug](https://github.com/modelpath-dev/Bitwiser-1q1/issues/new/choose). Use synthetic prompts and tiny fixtures. Omit model weights, local paths, private prompts and raw scanner output.

## Running locally

- Keep the server on the default loopback address. The local API is designed for a single trusted user and has no account login. Avoid exposing it through public tunnels or shared networks.
- Only load trusted models and review their licenses before sharing compressed copies. The scanner reads metadata. A GGUF signature does not establish that a file is safe or complete.
- The model list includes absolute paths. Prompts can appear in local process arguments. Keep prompts, calibration text, logs and screenshots free of secrets.
- Outputs and importance matrices remain in `compressed/`. Review the contents before sharing files or switching source models.
