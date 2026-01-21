from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import requests


def retry_on_exception(max_attempts=3):
    """Decorator for retrying functions with exponential backoff"""
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((requests.RequestException, ConnectionError)),
        reraise=True
    )
