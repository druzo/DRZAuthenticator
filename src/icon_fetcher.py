import hashlib
import io
import os
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from PIL import Image

_CACHE_DIR = os.path.join(os.path.expanduser("~"), ".cache", "drz_authenticator", "icons")
_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"


def _cache_path(uri: str) -> str:
    os.makedirs(_CACHE_DIR, exist_ok=True)
    return os.path.join(_CACHE_DIR, hashlib.sha256(uri.encode()).hexdigest() + ".png")


def cached_icon_path(uri: str) -> str | None:
    """Check if icon is already cached for *uri*. Returns path if found, None otherwise."""
    cache_file = _cache_path(uri)
    return cache_file if os.path.isfile(cache_file) else None


def fetch_icon(key_uri: str) -> str | None:
    """Fetch favicon for *key_uri*. Returns cached PNG path or None."""
    if not key_uri or not key_uri.strip():
        return None

    cache = _cache_path(key_uri)
    if os.path.isfile(cache):
        return cache

    uri = key_uri.strip()
    if not uri.startswith(("http://", "https://")):
        uri = "https://" + uri

    try:
        html = requests.get(uri, timeout=5, headers={"User-Agent": _UA}, allow_redirects=True)
        html.raise_for_status()
        soup = BeautifulSoup(html.text, "html.parser")

        icon_href = None
        for tag in soup.find_all("link", attrs={"rel": True}):
            rel = tag.get("rel")
            if isinstance(rel, str):
                rel = [rel]
            if any("icon" in r.lower() for r in rel):
                icon_href = tag.get("href")
                break

        if icon_href:
            icon_url = urljoin(uri, icon_href)
        else:
            parsed = requests.utils.urlparse(uri)
            icon_url = f"{parsed.scheme}://{parsed.netloc}/favicon.ico"

        resp = requests.get(icon_url, timeout=5, headers={"User-Agent": _UA}, allow_redirects=True)
        resp.raise_for_status()

        img = Image.open(io.BytesIO(resp.content))
        img = img.convert("RGBA")
        img.save(cache, "PNG")
        return cache
    except Exception:
        return None
