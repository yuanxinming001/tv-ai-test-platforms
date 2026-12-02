import unittest
from unittest.mock import Mock
from test_modules.stability.metrics import parse_top, collect

class MetricsTests(unittest.TestCase):
    def test_toybox_glued_sort_brackets(self):
        sample = "PID USER PR NI VIRT RES SHR S[%CPU] %MEM TIME+ ARGS\n12 user 20 0 1M 1M 1M S 12.5 1 0:01 com.test.app\n13 user 20 0 1M 1M 1M S 2.5 1 0:01 com.test.app:remote\n"
        self.assertEqual(parse_top(sample + sample, 'com.test.app'), 15)
    def test_alternate_cpu_header(self):
        sample = "PID CPU% NAME\n12 3.5 com.test.app\n"
        self.assertEqual(parse_top(sample + sample, 'com.test.app'), 3.5)
    def test_unknown_and_single_window(self):
        self.assertIsNone(parse_top('PID %CPU ARGS\n12 4 com.test.app', 'com.test.app'))
        self.assertIsNone(parse_top('unrecognized output', 'com.test.app'))
    def test_unavailable_cpu_does_not_abort(self):
        result = collect(Mock(return_value='invalid output'), 'box', 'com.test.app', 'TOTAL PSS: 1024')
        self.assertEqual(result['metrics']['pss_mb'], 1)
        self.assertNotIn('cpu_percent', result['metrics'])
        self.assertTrue(result['metric_errors'])
