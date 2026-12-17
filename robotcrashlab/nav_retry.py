"""Bounded Nav2 retry policy, independent of the injected fault schedule."""

def retryable(status, error, attempt_index):
    # action_msgs STATUS_ABORTED=6; FollowPath TF_ERROR=102.
    return attempt_index == 0 and status == 6 and error == 102

def should_pause(healthy, attempt_index, pause_requested):
    """Cancel an active goal once when the observed scan stream is unhealthy."""
    return healthy is False and attempt_index == 0 and not pause_requested

def can_resume(status, error, attempt_index, pause_requested, cancel_accepted):
    """Never reissue while the previous goal is active or cancellation uncertain."""
    if attempt_index != 0:
        return False
    if status == 5: # STATUS_CANCELED
        return pause_requested and cancel_accepted
    return retryable(status,error,attempt_index)
