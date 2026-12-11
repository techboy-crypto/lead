import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup

from config import (
    EMAIL_CRAWL_DELAY_SECONDS,
    EMAIL_CRAWL_TIMEOUT_SECONDS,
    MAX_EMAIL_PAGES_PER_SITE,
    USER_AGENT,
)
from utils.validators import extract_emails_from_text, is_safe_public_url


CONTACT_KEYWORDS = ("contact", "about", "support", "reach", "connect", "get-in-touch")


def _is_allowed_by_robots(base_url: str, target_url: str) -> bool:
    """Check robots.txt for the target URL; allow if robots.txt is unavailable."""
    parsed = urlparse(base_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    safe, _ = is_safe_public_url(robots_url)
    if not safe:
        return False

    rp = RobotFileParser()
    try:
        resp = requests.get(
            robots_url,
            headers={"User-Agent": USER_AGENT},
            timeout=EMAIL_CRAWL_TIMEOUT_SECONDS,
        )
        if resp.status_code == 200:
            rp.parse(resp.text.splitlines())
            return rp.can_fetch(USER_AGENT, target_url)
    except Exception:
        pass
    return True


def _extract_from_html(html: str) -> list[str]:
    """Extract emails from both mailto: links and visible page text."""
    soup = BeautifulSoup(html, "html.parser")
    found: list[str] = []
    seen: set[str] = set()

    # 1. Extract mailto: links
    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        if href.lower().startswith("mailto:"):
            addr = href[7:].split("?")[0].strip()
            for email in extract_emails_from_text(addr):
                if email.lower() not in seen:
                    seen.add(email.lower())
                    found.append(email)

    # 2. Extract from visible text
    text = soup.get_text(separator=" ")
    for email in extract_emails_from_text(text):
        if email.lower() not in seen:
            seen.add(email.lower())
            found.append(email)

    return found


def _find_contact_links(base_url: str, html: str) -> list[str]:
    """Find internal links likely to be Contact or About pages."""
    soup = BeautifulSoup(html, "html.parser")
    base_netloc = urlparse(base_url).netloc.lower()
    links: list[str] = []
    seen: set[str] = set()

    for tag in soup.find_all("a", href=True):
        href = tag["href"].strip()
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)
        if parsed.scheme not in ("http", "https"):
            continue
        if parsed.netloc.lower() != base_netloc:
            continue

        link_text = (tag.get_text() or "").lower()
        path_lower = parsed.path.lower()
        if any(kw in path_lower or kw in link_text for kw in CONTACT_KEYWORDS):
            clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
            if clean_url not in seen and clean_url != base_url:
                seen.add(clean_url)
                links.append(clean_url)

    return links[: MAX_EMAIL_PAGES_PER_SITE - 1]


def discover_email_for_website(website_url: str) -> dict[str, str]:
    """
    Visit a publicly accessible business website, check homepage and Contact/About
    pages, and extract publicly published email addresses.
    """
    if not website_url or website_url == "Not Available":
        return {
            "email": "Not Available",
            "email_status": "No Website",
            "email_source_url": "Not Available",
        }

    safe, reason = is_safe_public_url(website_url)
    if not safe:
        return {
            "email": "Not Available",
            "email_status": f"Blocked ({reason})",
            "email_source_url": "Not Available",
        }

    if not _is_allowed_by_robots(website_url, website_url):
        return {
            "email": "Not Available",
            "email_status": "Blocked by robots.txt",
            "email_source_url": "Not Available",
        }

    headers = {"User-Agent": USER_AGENT}
    pages_to_check = [website_url]
    checked: set[str] = set()
    all_emails: list[str] = []
    seen_emails: set[str] = set()
    source_url = "Not Available"

    try:
        resp = requests.get(
            website_url,
            headers=headers,
            timeout=EMAIL_CRAWL_TIMEOUT_SECONDS,
            allow_redirects=True,
        )
        # Re-check final URL after redirects for SSRF safety
        final_safe, _ = is_safe_public_url(resp.url)
        if not final_safe or resp.status_code != 200:
            return {
                "email": "Not Available",
                "email_status": "Email Not Found",
                "email_source_url": "Not Available",
            }

        checked.add(website_url)
        emails = _extract_from_html(resp.text)
        if emails:
            for e in emails:
                if e.lower() not in seen_emails:
                    seen_emails.add(e.lower())
                    all_emails.append(e)
            source_url = resp.url

        # Queue Contact/About pages if we still want to check them
        if not all_emails:
            pages_to_check.extend(_find_contact_links(resp.url, resp.text))

        for page_url in pages_to_check[1:]:
            if page_url in checked:
                continue
            checked.add(page_url)

            p_safe, _ = is_safe_public_url(page_url)
            if not p_safe or not _is_allowed_by_robots(website_url, page_url):
                continue

            time.sleep(EMAIL_CRAWL_DELAY_SECONDS)
            try:
                p_resp = requests.get(
                    page_url,
                    headers=headers,
                    timeout=EMAIL_CRAWL_TIMEOUT_SECONDS,
                    allow_redirects=True,
                )
                if p_resp.status_code == 200 and is_safe_public_url(p_resp.url)[0]:
                    p_emails = _extract_from_html(p_resp.text)
                    if p_emails:
                        for e in p_emails:
                            if e.lower() not in seen_emails:
                                seen_emails.add(e.lower())
                                all_emails.append(e)
                        if source_url == "Not Available":
                            source_url = p_resp.url
                        break
            except requests.RequestException:
                continue

    except requests.RequestException:
        return {
            "email": "Not Available",
            "email_status": "Website Unreachable",
            "email_source_url": "Not Available",
        }

    if all_emails:
        return {
            "email": ", ".join(all_emails),
            "email_status": "Email Found (Unverified)",
            "email_source_url": source_url,
        }

    return {
        "email": "Not Available",
        "email_status": "Email Not Found",
        "email_source_url": "Not Available",
    }
