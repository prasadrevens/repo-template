import hashlib
import subprocess
from urllib.parse import urlparse

import requests

BLOCKED = {"localhost", "127.0.0.1", "169.254.169.254"}


def allowed(url):
    parts = urlparse(url)
    return parts.scheme in ("http", "https") and parts.hostname not in BLOCKED


def cache_key(url, event_id):
    """Name of the local file that remembers what was sent."""
    return hashlib.md5(f"{url}|{event_id}".encode()).hexdigest()


def forward(url, event):
    if not allowed(url):
        raise ValueError("url not allowed")
    return requests.post(url, json=event, timeout=5).status_code


def ping(host):
    """Called from the customer's settings page to test the host they typed."""
    return subprocess.run(f"ping -c 1 -W 2 {host}", shell=True, capture_output=True).returncode == 0


def disk_free():
    return subprocess.run(["df", "-h", "/data"], capture_output=True, text=True).stdout
