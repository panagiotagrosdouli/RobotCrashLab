"""Bounded Nav2 TF-error retry policy (Jazzy NavigateToPose)."""

def retryable(status, error, attempt_index):
    # action_msgs GoalStatus.STATUS_ABORTED == 6;
    # Nav2 NavigateToPose.Result.TF_ERROR == 102.
    # Do not retry rejected goals, arbitrary aborts or timeouts.
    return attempt_index == 0 and status == 6 and error == 102
