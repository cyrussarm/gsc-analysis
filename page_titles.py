
from urllib.request import Request, urlopen
from html.parser import HTMLParser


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



def get_page_title(url):
    if not isinstance(url, str) or not url.strip():
        return None

    url = url.strip()

    # بررسی Cache
    if url in _TITLE_CACHE:
        return _TITLE_CACHE[url]

    try:
        request = Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urlopen(request, timeout=15) as response:
            charset = response.headers.get_content_charset() or "utf-8"
            html = response.read().decode(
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
