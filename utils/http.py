import requests
import time
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


def request_with_timeout(
    url: str,
    method: str = "GET",
    timeout: int = 10,
    max_retries: int = 3,
    backoff_base: float = 1.0,
    **kwargs
) -> requests.Response:
    """
    Make HTTP request with exponential backoff retry logic.
    
    Args:
        url: Target URL
        method: HTTP method (GET, POST, etc.)
        timeout: Request timeout in seconds
        max_retries: Maximum retry attempts
        backoff_base: Base for exponential backoff
        **kwargs: Additional arguments to pass to requests
    
    Returns:
        Response object
    
    Raises:
        requests.RequestException: If all retries fail
    """
    for attempt in range(max_retries):
        try:
            response = requests.request(method, url, timeout=timeout, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.HTTPError as e:
            # Do not retry on 404 Not Found - it won't change on retry
            if e.response is not None and e.response.status_code == 404:
                return e.response # return the 404 response to let the caller handle it (or raise it)
            
            if attempt == max_retries - 1:
                logger.error(f"Request failed after {max_retries} attempts: {url}")
                raise
            wait_time = backoff_base * (2 ** attempt)
            logger.warning(f"Request failed, retrying in {wait_time}s: {str(e)}")
            time.sleep(wait_time)
        except requests.RequestException as e:
            if attempt == max_retries - 1:
                logger.error(f"Request failed after {max_retries} attempts: {url}")
                raise
            wait_time = backoff_base * (2 ** attempt)
            logger.warning(f"Request failed, retrying in {wait_time}s: {str(e)}")
            time.sleep(wait_time)


def fetch_json(url, params=None, headers=None):
    """Fetch and parse JSON from URL."""
    response = request_with_timeout(url, params=params, headers=headers)
    return response.json()
