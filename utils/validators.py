import ipaddress
import re
import socket
from urllib.parse import urlparse

EMAIL_REGEX = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "169.254.169.254",
    "metadata.aws.internal",
}


def is_safe_public_url(url: str) -> tuple[bool, str]:
    """
    Validate that a URL is HTTP/HTTPS and does not resolve to private,
    loopback, link-local, or cloud metadata IP addresses (SSRF protection).
    """
    if not url or not isinstance(url, str):
        return False, "Empty or invalid URL"

    try:
        parsed = urlparse(url.strip())
    except Exception:
        return False, "Malformed URL"

    if parsed.scheme not in ("http", "https"):
        return False, "Unsupported URL scheme"

    hostname = parsed.hostname
    if not hostname:
        return False, "Missing hostname"

    lower_host = hostname.lower()
    if lower_host in BLOCKED_HOSTNAMES or lower_host.endswith(".local"):
        return False, "Blocked internal or metadata hostname"

    # Check if hostname is an IP literal first
    try:
        ip_obj = ipaddress.ip_address(hostname)
        if _is_restricted_ip(ip_obj):
            return False, "Blocked private or reserved IP address"
        return True, ""
    except ValueError:
        pass

    # Resolve DNS to verify none of the resolved IPs are private/reserved
    try:
        addr_info = socket.getaddrinfo(hostname, None)
        for info in addr_info:
            ip_str = info[4][0]
            # Strip IPv6 zone index if present
            ip_str = ip_str.split("%")[0]
            ip_obj = ipaddress.ip_address(ip_str)
            if _is_restricted_ip(ip_obj):
                return False, "Hostname resolves to a private or reserved IP"
    except socket.gaierror:
        return False, "Could not resolve hostname"
    except Exception:
        return False, "DNS validation error"

    return True, ""


def _is_restricted_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """Return True if the IP is private, loopback, link-local, multicast, or reserved."""
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def extract_emails_from_text(text: str) -> list[str]:
    """Extract unique, valid-looking email addresses from text."""
    if not text:
        return []
    matches = EMAIL_REGEX.findall(text)
    seen = set()
    cleaned = []
    for email in matches:
        lower = email.lower()
        # Filter out common false positives like image/file extensions
        if lower.endswith((".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".css", ".js")):
            continue
        if lower not in seen:
            seen.add(lower)
            cleaned.append(email)
    return cleaned
