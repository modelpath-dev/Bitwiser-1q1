import io
import unittest
from contextlib import redirect_stdout

from examples import prompt_demo, scan_demo


class DemoTest(unittest.TestCase):
    def test_scanner_reports_only_the_synthetic_header(self):
        output = io.StringIO()
        with redirect_stdout(output):
            scan_demo.main()
        self.assertEqual(output.getvalue().strip(), "sample.gguf  Q4_K_M  57 bytes")

    def test_prompt_example_shows_both_template_choices(self):
        output = io.StringIO()
        with redirect_stdout(output):
            prompt_demo.main()
        self.assertIn("[INST] Hello [/INST]", output.getvalue())
        self.assertIn("<|start_header_id|>user<|end_header_id|>", output.getvalue())
