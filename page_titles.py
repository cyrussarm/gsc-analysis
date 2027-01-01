import ipaddress
import socket

from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin
from urllib.request import (
    Request,
    HTTPRedirectHandler,
    build_opener,
)

_TITLE_CACHE = {}


class TitleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title_parts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)


def is_public_host(hostname):
    try:
        addresses = socket.getaddrinfo(hostname, None)

        if not addresses:
            return False

        for address in addresses:
            ip = ipaddress.ip_address(address[4][0])

            if not ip.is_global:
                return False

        return True

    except (socket.gaierror, ValueError):
        return False

class SafeRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target_url = urljoin(req.full_url, newurl)

        try:
            parsed = urlsplit(target_url)
            original = urlsplit(req.full_url)

            if (
                parsed.scheme not in ("http", "https")
                or not parsed.hostname
                or parsed.username
                or parsed.password
                or parsed.port not in (None, 80, 443)
                or parsed.hostname.lower() != original.hostname.lower()
                or not is_public_host(parsed.hostname)
            ):
                return None

        except ValueError:
            return None

        return super().redirect_request(
            req, fp, code, msg, headers, target_url
        )

def get_page_title(url):
    if not isinstance(url, str) or not url.strip():
        return None

    url = url.strip()
    try:
        parsed = urlsplit(url)

        if (
            parsed.scheme.lower() not in ("http", "https")
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.port not in (None, 80, 443)
            or not is_public_host(parsed.hostname)
        ):
            return None

    except ValueError:
        return None

    # بررسی Cache
    if url in _TITLE_CACHE:
        return _TITLE_CACHE[url]

    try:
        request = Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        opener = build_opener(SafeRedirectHandler)
        with opener.open(request, timeout=15) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            html = response.read(1024 * 1024).decode(
                charset,
                errors="replace"
            )

        parser = TitleParser()
        parser.feed(html)

        title = " ".join(" ".join(parser.title_parts).split())

        result = title or None

    except Exception:
        result = None

    # ذخیره نتیجه، حتی اگر عنوان پیدا نشده باشد
    _TITLE_CACHE[url] = result

    return result
