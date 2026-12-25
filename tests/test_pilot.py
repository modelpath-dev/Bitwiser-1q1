import json
from pathlib import Path
import tempfile
import unittest
from benchmark import consume_sse, check_expectation, percentile
from serve import command


def event(delta=None, finish=None):
    return 'data: '+json.dumps({'choices':[{'delta': delta or {}, 'finish_reason':finish}]})+'\n'


class StreamMetricsTest(unittest.TestCase):
    def test_role_chunk_is_not_ttft_and_tool_fragments_are_assembled(self):
        times=iter([10.01,10.05,10.08,10.10,10.12])
        result=consume_sse([
            event({'role':'assistant'}),
            event({'tool_calls':[{'index':0,'function':{'name':'lookup','arguments':'{"city":'}}]}),
            event({'tool_calls':[{'index':0,'function':{'arguments':'"Delhi"}'}}]}),
            event(finish='tool_calls'), 'data: [DONE]\n',
        ],10,clock=lambda:next(times))
        self.assertAlmostEqual(result['ttft_ms'],50)
        self.assertIsNone(result['first_content_ms'])
        self.assertAlmostEqual(result['tool_complete_ms'],100)
        self.assertTrue(check_expectation({'expected_tool':{'name':'lookup','arguments':{'city':'Delhi'}}},result))
        self.assertFalse(check_expectation({'expected_tool':{'name':'lookup','arguments':{'city':'Mumbai'}}},result))

    def test_dropped_stream_and_invalid_json_fail(self):
        with self.assertRaises(ValueError):
            consume_sse([event({'content':'partial'})],0,clock=lambda:1)
        with self.assertRaises(ValueError):
            consume_sse([event({'tool_calls':[{'index':0,'function':{'name':'lookup','arguments':'{'}}]},'tool_calls'),'data: [DONE]'],0,clock=lambda:1)

    def test_unchecked_text_and_truncation_do_not_pass(self):
        result={'finish_reason':'stop','tool_calls':[],'content':'Hello'}
        self.assertIsNone(check_expectation({},result))
        self.assertTrue(check_expectation({'expect_no_tools':True},result))
        result['finish_reason']='length'
        self.assertFalse(check_expectation({'expect_no_tools':True},result))

    def test_empty_percentile_is_not_reported_as_fast(self):
        self.assertIsNone(percentile([None],.95))
        self.assertEqual(percentile([100,200,None],.95),200)


class ServingSafetyTest(unittest.TestCase):
    def test_external_binding_requires_key_file(self):
        with tempfile.TemporaryDirectory() as d:
            model=Path(d)/'model.gguf';model.write_bytes(b'GGUF')
            with self.assertRaises(ValueError):
                command(model,host='0.0.0.0')
            key=Path(d)/'api-key';key.write_text('# only a comment\n')
            with self.assertRaises(ValueError):
                command(model,host='0.0.0.0',api_key_file=key)
            key.write_text('test-only-key')
            args=command(model,host='0.0.0.0',api_key_file=key)
            self.assertNotIn('test-only-key',args)
            self.assertIn('--api-key-file',args)
            self.assertIn('--jinja',args)
            self.assertIn('{"enable_thinking": false}',args)


if __name__=='__main__':
    unittest.main()
