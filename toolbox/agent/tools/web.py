"""web: fetch_url, a GET of one public web page as plain text. Off unless --allow-fetch.

Only http and https; at most 3 redirects, each hop checked again; at most 1 MB; no cookies and no
key. A host whose addresses are private, loopback or otherwise not public is refused unless it was
named with --allow-host. The text goes back to the model fenced as data, like every tool output.
"""
import html.parser
import ipaddress
import socket
import urllib.error
import urllib.parse
import urllib.request

from safety import OPENER, Refused

FETCH_CAP, FETCH_SECONDS, FETCH_REDIRECTS = 1_000_000, 30, 3
TEXT_KINDS = ("application/json", "application/xml", "application/xhtml+xml")


class PageText(html.parser.HTMLParser):
    """The readable text of an HTML page: no tags, scripts or styles; a new line per block."""
    HIDDEN, BLOCKS = {"script", "style", "noscript", "template"}, {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4"}

    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attrs):
        self.hidden += tag in self.HIDDEN
        if tag in self.BLOCKS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        self.hidden = max(0, self.hidden - (tag in self.HIDDEN))

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

    def text(self):
        lines = (" ".join(line.split()) for line in "".join(self.parts).splitlines())
        return "\n".join(line for line in lines if line)


def check_host(url, allowed_hosts):
    """Refuse a URL that is not http(s), or whose host is private or local and not allowed."""
    parts = urllib.parse.urlsplit(url)
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
    except ValueError:
        raise Refused("the URL's port is not a number")
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username:
        raise Refused("only http and https URLs, without a user name, can be fetched")
    if parts.hostname.lower() in allowed_hosts:
        return
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(parts.hostname, port, proto=socket.IPPROTO_TCP)}
    except (socket.gaierror, UnicodeError):
        raise Refused(f"'{parts.hostname}' was not found")
    if not all(ipaddress.ip_address(address.split("%")[0]).is_global for address in addresses):
        raise Refused(f"'{parts.hostname}' is a private or local address (allowed only with --allow-host)")


def fetch_url(url, allowed_hosts):
    if not isinstance(url, str):
        raise Refused("url must be text")
    for _ in range(FETCH_REDIRECTS + 1):
        check_host(url, allowed_hosts)  # every hop, so a redirect cannot lead to a private address
        request = urllib.request.Request(url, headers={"User-Agent": "mini-agent"})
        try:
            with OPENER.open(request, timeout=FETCH_SECONDS) as response:
                kind, charset = response.headers.get_content_type(), response.headers.get_content_charset()
                data = response.read(FETCH_CAP)
            break
        except urllib.error.HTTPError as error:
            if not (300 <= error.code < 400 and error.headers.get("Location")):
                raise Refused(f"HTTP {error.code}")
            url = urllib.parse.urljoin(url, error.headers["Location"])
        except (OSError, ValueError) as error:
            raise Refused(f"could not fetch it: {getattr(error, 'reason', error)}")
    else:
        raise Refused(f"more than {FETCH_REDIRECTS} redirects")
    if not (kind.startswith("text/") or kind in TEXT_KINDS):
        raise Refused(f"not a text page ({kind})")
    try:
        text = data.decode(charset or "utf-8", errors="replace")
    except LookupError:  # a charset Python does not know
        text = data.decode("utf-8", errors="replace")
    if "html" in kind:
        page = PageText()
        page.feed(text)
        text = page.text()
    return f"The text of {url}:\n{text}"
