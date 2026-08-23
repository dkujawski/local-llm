from config import MAX_RETRIES, TRANSIENT_ERROR_CODES


def should_retry(attempt: int, error_code: int) -> bool:
    """Return whether a failed request should be attempted again."""
    raise NotImplementedError
