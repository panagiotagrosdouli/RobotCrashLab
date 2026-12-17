import unittest
from robotcrashlab.nav_retry import retryable, should_pause, can_resume

class RetryTests(unittest.TestCase):
    def test_tf_abort_once(self):
        self.assertTrue(retryable(6,102,0))
        self.assertFalse(retryable(6,102,1))
    def test_other_outcomes_not_retried(self):
        for status,error in [(4,0),(6,101),(6,103),(6,208),(5,102),(None,None)]:
            with self.subTest(status=status,error=error):
                self.assertFalse(retryable(status,error,0))
    def test_pause_only_observed_stale(self):
        self.assertTrue(should_pause(False,0,False))
        for healthy,attempt,requested in [(None,0,False),(True,0,False),(False,1,False),(False,0,True)]:
            self.assertFalse(should_pause(healthy,attempt,requested))
    def test_cancel_requires_ack_and_terminal_result(self):
        self.assertTrue(can_resume(5,0,0,True,True))
        self.assertFalse(can_resume(5,0,0,True,False))
        self.assertFalse(can_resume(5,0,0,False,True))
        self.assertFalse(can_resume(None,None,0,True,True))
        self.assertFalse(can_resume(5,0,1,True,True))
    def test_tf_and_no_path(self):
        self.assertTrue(can_resume(6,102,0,False,False))
        self.assertFalse(can_resume(6,208,0,False,False))
