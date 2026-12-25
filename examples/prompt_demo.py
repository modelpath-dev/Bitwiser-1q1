"""Inspect prompt selection without reading weights or starting llama.cpp."""

from prompts import format_prompt


def main():
    # A Mistral model can identify its architecture as "llama" in GGUF.
    for name in ("Mistral-7B-Instruct.gguf", "local.gguf"):
        prompt, stops = format_prompt(name, "llama", "Hello")
        print(name)
        print("  First line:", prompt.splitlines()[0])
        print("  Stop strings:", ", ".join(stops))


if __name__ == "__main__":
    main()
