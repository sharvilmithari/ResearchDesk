"""Validation for external links and framing for untrusted evidence."""
from html import escape
import ipaddress
import re
from urllib.parse import urlsplit


def validate_public_url(url: str) -> str:
    """Validate a display/search URL. Never use it as a server-side fetch target."""
    url = url.strip()
    try:
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if (parsed.scheme not in {"http", "https"} or not host or parsed.username or parsed.password
                or not re.fullmatch(r"[a-z0-9.-]+", host) or "." not in host
                or host.endswith((".local", ".localhost", ".internal", ".test")) or parsed.port not in {None, 80, 443}
                or re.search(r"[\s\\<>]", url)):
            raise ValueError()
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            if host.split(".")[-1].isdigit():
                raise ValueError() from None
        else:
            if not address.is_global or address.is_multicast:
                raise ValueError()
    except ValueError:
        raise ValueError("Enter a valid public website address.") from None
    return url


def wrap_untrusted_content(source_label: str, text: str, max_chars: int = 4000) -> str:
    return f'<untrusted_external_data source="{escape(source_label)}">\n{escape(text.strip()[:max_chars])}\n</untrusted_external_data>'
