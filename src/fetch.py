import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

TIMEOUT_SECONDS = 30

_session = requests.Session()
_session.mount(
    "https://",
    HTTPAdapter(
        max_retries=Retry(
            total=3, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504)
        )
    ),
)


def get(url: str) -> str:
    response = _session.get(url, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.text
