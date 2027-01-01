import sys
import unittest
from unittest.mock import Mock, patch

with patch.dict(sys.modules, {"psutil": Mock()}):
    import inference
from prompts import format_prompt


class BuildCommandTest(unittest.TestCase):
    def test_formatted_prompt_is_passed_once_with_both_llama_stops(self):
        prompt, stops = format_prompt("local.gguf", "llama", "One two")
        with patch.object(inference, "CLI_BIN", Mock(exists=Mock(return_value=True))):
            args = inference.build_command("demo.gguf", prompt, threads=2, stop_tokens=stops)

        self.assertIn("-no-cnv", args)
        self.assertEqual(args.count("-p"), 1)
        self.assertEqual(args[args.index("-p") + 1], prompt)
        self.assertEqual(
            [args[i + 1] for i, arg in enumerate(args) if arg == "-r"],
            ["<|eot_id|>", "<|end_of_text|>"],
        )


if __name__ == "__main__":
    unittest.main()
