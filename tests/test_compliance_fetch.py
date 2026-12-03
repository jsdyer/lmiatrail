from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import compliance


class ComplianceFetchTests(unittest.TestCase):
    @patch('compliance.subprocess.run')
    @patch('compliance.which', return_value='/usr/bin/curl')
    @patch('compliance.urlopen', side_effect=TimeoutError)
    def test_retry_reads_the_same_ircc_feed(self, request, which, run):
        run.return_value.stdout = b'{"list":[]}'
        self.assertEqual(compliance.fetch_decisions(), run.return_value.stdout)
        self.assertEqual(run.call_args.args[0][-1], compliance.FEED)
        self.assertTrue(run.call_args.kwargs['check'])
