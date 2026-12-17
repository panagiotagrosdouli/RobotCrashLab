import unittest
from robotcrashlab.nav_retry import retryable

class RetryTests(unittest.TestCase):
    def test_tf_abort_once(self):
        self.assertTrue(retryable(6,102,0))
        self.assertFalse(retryable(6,102,1))
    def test_other_outcomes_not_retried(self):
        for status,error in [(4,0),(6,101),(6,103),(5,102),(None,None)]:
            with self.subTest(status=status,error=error):
                self.assertFalse(retryable(status,error,0))
