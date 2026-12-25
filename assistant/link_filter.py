"""Removes every link and image that does not point to ibm.com (DESIGN.md section 5).

Runs on every reply after the model and before the visitor sees it.
Only https URLs whose host is exactly ibm.com or ends in .ibm.com are kept.
"""

import re
from urllib.parse import urlsplit

_HOST = re.compile(r"[a-z0-9.-]+")


def is_allowed_url(url: str) -> bool:
    if not url.isascii() or any(c.isspace() or c == "\\" or ord(c) < 32 for c in url):
        return False
    try:
        parts = urlsplit(url)
        host = parts.hostname
    except ValueError:
        return False
    if parts.scheme != "https" or parts.username is not None or parts.password is not None:
        return False
    if not host or not _HOST.fullmatch(host):
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


_MD_IMAGE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]*)>?[^)]*\)")
_MD_LINK = re.compile(r"\[([^\]]*)\]\(\s*<?([^)\s>]*)>?[^)]*\)")
_MD_REF_DEF = re.compile(r"^[ ]{0,3}\[[^\]]+\]:[ \t]*<?([^\s>]*)>?.*$", re.MULTILINE)
_AUTOLINK = re.compile(r"<([a-zA-Z][a-zA-Z0-9+.-]*:[^\s<>]*)>")
_HTML_TAG = re.compile(r"<\s*[a-zA-Z][^<>]*>")
_URL_ATTR = re.compile(
    r"""\b(?:href|src|srcset|data|action|poster|background|formaction|xlink:href|cite|longdesc|ping|manifest)
        \s*=\s*("[^"]*"|'[^']*'|[^\s>]+)""",
    re.IGNORECASE | re.VERBOSE,
)
_BARE_URL = re.compile(
    r"""(?<![\w/])(?:[a-zA-Z][a-zA-Z0-9+.-]*://|www\.|(?:javascript|data|vbscript|mailto|tel|file):)[^\s<>"')\]]+""",
    re.IGNORECASE,
)


def _html_tag(match: re.Match) -> str:
    for attr in _URL_ATTR.finditer(match.group(0)):
        value = attr.group(1).strip("\"'")
        urls = [v.split()[0] for v in value.split(",") if v.split()] if "," in value else [value]
        if not all(is_allowed_url(u) for u in urls):
            return ""
    return match.group(0)


def _bare_url(match: re.Match) -> str:
    token = match.group(0)
    url = token.rstrip(".,;:!?")
    return match.group(0) if is_allowed_url(url) else ""


def filter_reply(text: str) -> str:
    text = _MD_IMAGE.sub(lambda m: m.group(0) if is_allowed_url(m.group(1)) else "", text)
    text = _MD_LINK.sub(lambda m: m.group(0) if is_allowed_url(m.group(2)) else m.group(1), text)
    text = _MD_REF_DEF.sub(lambda m: m.group(0) if is_allowed_url(m.group(1)) else "", text)
    text = _AUTOLINK.sub(lambda m: m.group(0) if is_allowed_url(m.group(1)) else "", text)
    text = _HTML_TAG.sub(_html_tag, text)
    return _BARE_URL.sub(_bare_url, text)
