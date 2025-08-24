import requests
from urllib.parse import urljoin

def build_url(base_url: str, endpoint: str) -> str:
    base = base_url if base_url.endswith("/") else base_url + "/"
    return urljoin(base, endpoint.lstrip("/"))

def post_key_if_provided(api_key: str, base_url: str, key_endpoint: str, timeout: int):
    if not api_key:
        return
    key_url = build_url(base_url, key_endpoint)
    r = requests.post(key_url, json={"val": api_key}, timeout=timeout)
    r.raise_for_status()

def stream_chat(base_url: str, stream_endpoint: str, prompt: str, timeout: int):
    stream_url = build_url(base_url, stream_endpoint)
    headers = {"Accept": "application/x-ndjson, application/json"}
    return requests.post(stream_url, json={"prompt": prompt}, stream=True, headers=headers, timeout=timeout)

