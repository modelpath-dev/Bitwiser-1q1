import unittest

from prompts import format_prompt, get_prompt_template


class PromptTemplateTest(unittest.TestCase):
    def test_mistral_name_takes_precedence_over_llama_architecture(self):
        prompt, stops = format_prompt("Mistral-7B-Instruct.gguf", "llama", "Hello")
        self.assertEqual(prompt, "[INST] Hello [/INST]")
        self.assertEqual(stops, ["</s>"])

    def test_unrecognized_name_falls_back_to_architecture(self):
        prompt, stops = format_prompt("local.gguf", "qwen2", "Hello")
        self.assertIn("<|im_start|>user\nHello<|im_end|>", prompt)
        self.assertEqual(stops, ["<|im_end|>"])

    def test_unknown_family_preserves_the_prompt(self):
        self.assertEqual(format_prompt("local.gguf", None, "Hello"), ("Hello", []))

    def test_dolphin_name_does_not_match_phi_template(self):
        self.assertEqual(
            format_prompt("Dolphin.gguf", "llama", "Hello"),
            format_prompt("local.gguf", "llama", "Hello"),
        )
        self.assertEqual(format_prompt("Dolphin.gguf", None, "Hello"), ("Hello", []))

    def test_phi_names_keep_matching_phi_template(self):
        expected = format_prompt("local.gguf", "phi", "Hello")
        for model_name in ("Phi-3.gguf", "Phi3.gguf", "microsoft/Phi-4-mini.gguf"):
            with self.subTest(model_name=model_name):
                self.assertEqual(format_prompt(model_name, "llama", "Hello"), expected)

    def test_changing_a_returned_template_does_not_affect_the_next_call(self):
        for model_name in ("Mistral-7B-Instruct.gguf", "local.gguf"):
            with self.subTest(model_name=model_name):
                expected = format_prompt(model_name, None, "Hello")
                template = get_prompt_template(model_name)
                template["user"] = "changed {prompt}"
                template["stop"].append("DEMO")
                self.assertEqual(format_prompt(model_name, None, "Hello"), expected)
