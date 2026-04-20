# scraper/auto_scout.py — Smart policy scraper with garbage filtering

import re
import time
import random
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
]

BROWSER_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
    "Cache-Control": "max-age=0",
}

def _get_headers():
    h = BROWSER_HEADERS.copy()
    h["User-Agent"] = random.choice(USER_AGENTS)
    return h

DIRECT_POLICY_URLS = {
    # Facebook: has no static, scrape-friendly page. We recommend skipping it.
    # Using Meta's published policy on a developer-friendly endpoint:
    "facebook.com":    "https://www.facebook.com/privacy/policy/printable/",
    "instagram.com":   "https://help.instagram.com/519522125107875",
    "tiktok.com":      "https://www.tiktok.com/legal/page/row/privacy-policy/en",
    "youtube.com":     "https://www.youtube.com/static?template=terms",
    "google.com":      "https://policies.google.com/privacy",
    "twitter.com":     "https://twitter.com/en/privacy",
    "x.com":           "https://x.com/en/privacy",
    "linkedin.com":    "https://www.linkedin.com/legal/privacy-policy",
    "reddit.com":      "https://www.redditinc.com/policies/privacy-policy",
    "amazon.com":      "https://www.amazon.com/gp/help/customer/display.html?nodeId=GX7NJQ4ZB8MHFRNJ",
    "netflix.com":     "https://help.netflix.com/legal/privacy",
    "spotify.com":     "https://www.spotify.com/us/legal/privacy-policy/",
    "apple.com":       "https://www.apple.com/legal/privacy/en-ww/",
    "microsoft.com":   "https://privacy.microsoft.com/en-us/privacystatement",
    "ebay.com":        "https://www.ebay.com/help/policies/member-behaviour-policies/user-privacy-notice-privacy-policy?id=4260",
    "airbnb.com":      "https://www.airbnb.com/help/article/3175",
    "booking.com":     "https://www.booking.com/content/privacy.html",
    "duckduckgo.com":  "https://duckduckgo.com/privacy-simplified",
    "lemonde.fr":      "https://www.lemonde.fr/donnees-personnelles-et-cookies/",
    "spiegel.de":      "https://www.spiegel.de/datenschutz",
    "elpais.com":      "https://elpais.com/estaticos/politica-de-privacidad/",
    "wikipedia.org":   "https://foundation.wikimedia.org/wiki/Policy:Privacy_policy",
}

COMMON_POLICY_PATHS = [
    "/privacy", "/privacy-policy", "/privacy_policy", "/privacypolicy",
    "/privacy-notice", "/privacy-statement",
    "/legal/privacy", "/legal/privacy-policy",
    "/policies/privacy", "/policies/privacy-policy",
    "/terms", "/terms-of-service", "/tos", "/terms-and-conditions",
    "/legal", "/legal/terms",
]

POLICY_KEYWORDS = [
    "privacy", "privacy-policy", "privacy_policy",
    "terms", "terms-of-service", "terms-of-use",
    "legal", "tos", "conditions", "cookies",
]


def _get_domain(url: str) -> str:
    parsed = urlparse(url if "://" in url else "https://" + url)
    domain = parsed.netloc.lower()
    if domain.startswith("www."):
        domain = domain[4:]
    return domain


def _domain_matches(user_domain: str, known_domain: str) -> bool:
    return user_domain == known_domain or user_domain.endswith("." + known_domain)


def _is_meaningful_text(text: str) -> bool:
    """
    Returns True if `text` looks like normal human-readable prose.
    Rejects garbled / compressed / binary-like content.
    """
    if len(text) < 20:
        return False

    # Count "normal" characters: letters, digits, spaces, common punctuation
    normal_chars = sum(1 for c in text if c.isalnum() or c in ' .,;:!?\'"-()[]/\n\t')
    total = len(text)

    # If < 85% of chars are normal, it's probably garbled
    ratio = normal_chars / total if total > 0 else 0
    if ratio < 0.85:
        return False

    # Must have at least 3 real words with vowels (rules out symbol-heavy junk)
    words = text.split()
    vowel_words = [w for w in words if re.search(r'[aeiouAEIOU]', w) and len(w) >= 3]
    if len(vowel_words) < 3:
        return False

    return True


def _clean_text_block(text: str) -> str:
    """Normalizes whitespace and strips bizarre unicode."""
    # Remove control chars and weird unicode except common punctuation
    text = re.sub(r'[\x00-\x08\x0b-\x0c\x0e-\x1f\x7f]', ' ', text)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def _fetch_with_retries(url: str, max_retries: int = 3, timeout: int = 15):
    for attempt in range(max_retries):
        try:
            if attempt > 0:
                delay = random.uniform(1.5, 3.0)
                print(f"[scout]   Retry {attempt+1}/{max_retries} after {delay:.1f}s...")
                time.sleep(delay)

            resp = requests.get(url, headers=_get_headers(), timeout=timeout, allow_redirects=True)

            if resp.status_code == 200:
                # Force UTF-8 decoding if server didn't specify
                if resp.encoding is None or resp.encoding == 'ISO-8859-1':
                    resp.encoding = resp.apparent_encoding or 'utf-8'
                return resp.text
            elif resp.status_code in (403, 429):
                print(f"[scout]   Blocked (HTTP {resp.status_code}). Retrying...")
                continue
            elif resp.status_code == 404:
                return None
            else:
                print(f"[scout]   HTTP {resp.status_code} — retrying...")
                continue
        except requests.Timeout:
            print(f"[scout]   Timeout on attempt {attempt+1}")
            continue
        except requests.RequestException as e:
            print(f"[scout]   Error: {type(e).__name__}")
            continue
    return None


def _is_policy_link(href: str, text: str) -> bool:
    combined = (href + " " + text).lower()
    return any(kw in combined for kw in POLICY_KEYWORDS)


def _try_common_paths(base_url: str):
    parsed = urlparse(base_url if "://" in base_url else "https://" + base_url)
    root = f"{parsed.scheme or 'https'}://{parsed.netloc}"

    print(f"[scout] Trying common URL patterns on {root}...")
    for path in COMMON_POLICY_PATHS:
        test_url = root + path
        try:
            resp = requests.get(test_url, headers=_get_headers(), timeout=6, allow_redirects=True)
            if resp.status_code == 200 and len(resp.text) > 2000:
                print(f"[scout]   ✓ Found: {resp.url}")
                return resp.url
        except requests.RequestException:
            continue
    return None


def _find_via_homepage(base_url: str):
    print(f"[scout] Crawling homepage: {base_url}")
    html = _fetch_with_retries(base_url)
    if not html:
        return None

    soup = BeautifulSoup(html, "html.parser")
    candidates = []
    for tag in soup.find_all("a", href=True):
        href = tag["href"]
        text = tag.get_text(strip=True)
        if _is_policy_link(href, text):
            full = urljoin(base_url, href)
            candidates.append(full)

    if not candidates:
        return None

    for url in candidates:
        if "privacy" in url.lower():
            return url
    return candidates[0]


def find_policy_url(base_url: str):
    domain = _get_domain(base_url)

    for known_domain, direct_url in DIRECT_POLICY_URLS.items():
        if _domain_matches(domain, known_domain):
            print(f"[scout] ✓ Using known direct URL for {known_domain}")
            return direct_url

    direct = _try_common_paths(base_url)
    if direct:
        return direct

    return _find_via_homepage(base_url)


def extract_text_from_url(policy_url: str) -> str:
    """Fetches, cleans, and filters out garbled content from a policy page."""
    html = _fetch_with_retries(policy_url, max_retries=3, timeout=20)
    if not html:
        return ""

    soup = BeautifulSoup(html, "html.parser")

    # Strip noise tags
    for tag in soup(["script", "style", "nav", "footer", "header", "aside",
                     "noscript", "iframe", "form", "svg", "canvas"]):
        tag.decompose()

    # Strategy 1: Look for structured content
    main = soup.find("main") or soup.find("article") or soup.find(id=re.compile(r"content|main|policy", re.I))
    target = main if main else soup

    paragraphs = target.find_all(["p", "li", "h1", "h2", "h3", "h4"])
    texts = []
    seen = set()
    for p in paragraphs:
        txt = _clean_text_block(p.get_text(separator=" ", strip=True))
        # ── KEY FIX: filter out garbled/binary content ──
        if len(txt) >= 25 and _is_meaningful_text(txt) and txt not in seen:
            seen.add(txt)
            texts.append(txt)

    text = "\n".join(texts)

    # Strategy 2: If structured extraction fails, try body.get_text()
    if len(text.split()) < 100:
        print(f"[scout]   Structured extraction gave only {len(text.split())} words. Trying body extraction...")
        body = soup.find("body") or soup
        raw = body.get_text(separator="\n", strip=True)
        lines = [_clean_text_block(l) for l in raw.split("\n")]
        lines = [l for l in lines if len(l) >= 25 and _is_meaningful_text(l)]
        text = "\n".join(lines)

    return _clean_text_block(text)


def scrape_policy(base_url: str) -> dict:
    print(f"\n[scout] ═══ Scanning: {base_url} ═══")

    if not base_url.startswith(("http://", "https://")):
        base_url = "https://" + base_url

    policy_url = find_policy_url(base_url)

    if not policy_url:
        print("[scout] ✗ No policy URL found via any method.")
        return {"policy_url": None, "raw_text": ""}

    print(f"[scout] ✓ Policy URL: {policy_url}")
    raw_text = extract_text_from_url(policy_url)
    word_count = len(raw_text.split())
    print(f"[scout] ✓ Extracted {word_count} words of readable text.")

    if word_count < 100:
        print("[scout] ⚠ Too little readable text — site likely renders with JavaScript.")

    return {"policy_url": policy_url, "raw_text": raw_text}


if __name__ == "__main__":
    tests = [
        "https://www.netflix.com",
        "https://www.spotify.com",
        "https://www.linkedin.com",
        "https://policies.google.com/privacy",
        "https://www.facebook.com",
    ]
    for test_url in tests:
        result = scrape_policy(test_url)
        print(f"\nResult for {test_url}:")
        print(f"  Policy URL: {result['policy_url']}")
        print(f"  Words: {len(result['raw_text'].split())}")
        if result['raw_text']:
            print(f"  Sample: {result['raw_text'][:150]}")
        print("─" * 70)
