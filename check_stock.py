#!/usr/bin/env python3
"""
Stock checker: loads a product page, works out whether it's in stock,
and sends a push notification to your phone (via the free ntfy app) when it is.

Settings come from environment variables (set as GitHub secrets/variables):
  NTFY_TOPIC   - your private ntfy topic name (required for alerts)
  PRODUCT_URL  - page to watch (defaults to the Springfield 9mm 32rd mag)
  PRODUCT_NAME - name used in the alert
"""

import json
import os
import re
import sys
import urllib.request

PRODUCT_URL = os.environ.get(
    "PRODUCT_URL",
    "https://store.springfield-armory.com/saint-9mm-carbine-32-rnd-magazine",
)
PRODUCT_NAME = os.environ.get("PRODUCT_NAME", "Springfield 9mm 32rd Colt-pattern mag")
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def stock_status(html: str) -> str:
    """Return 'in', 'out', or 'unknown'."""
    signals = []

    # 1) Meta tags, e.g. <meta property="og:availability" content="oos">
    for m in re.finditer(
        r'<meta[^>]+(?:property|name)=["\'](?:og|product):availability["\'][^>]*>',
        html,
        re.I,
    ):
        c = re.search(r'content=["\']([^"\']+)', m.group(0), re.I)
        if c:
            signals.append(c.group(1).lower())

    # 2) Structured data, e.g. "availability": "https://schema.org/OutOfStock"
    for m in re.finditer(r'"availability"\s*:\s*"([^"]+)"', html, re.I):
        signals.append(m.group(1).lower())

    out_words = ("oos", "outofstock", "out of stock", "soldout", "sold out", "discontinued")
    in_words = ("instock", "in stock", "limitedavailability", "onlineonly")

    norm = [s.replace("https://schema.org/", "").replace("http://schema.org/", "") for s in signals]
    if any(any(w == s or w in s for w in out_words) for s in norm):
        return "out"
    if any(any(w == s or w in s for w in in_words) for s in norm):
        return "in"

    # 3) Fallback: look at the page text / buttons
    low = html.lower()
    if re.search(r"notify me when (?:it'?s )?ava?i?a?l?able", low) or "out of stock" in low:
        return "out"
    if re.search(r'add to cart', low):
        return "in"
    return "unknown"


def notify(title: str, message: str, priority: str = "urgent", tags: str = "rotating_light") -> None:
    if not NTFY_TOPIC:
        print("NTFY_TOPIC not set - skipping phone alert")
        return
    req = urllib.request.Request(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={
            "Title": title,
            "Priority": priority,
            "Tags": tags,
            "Click": PRODUCT_URL,
        },
        method="POST",
    )
    urllib.request.urlopen(req, timeout=30).read()
    print("Alert sent")


def main() -> int:
    if "--test-alert" in sys.argv:
        notify("Test alert", "Your stock checker can reach your phone.", priority="default", tags="white_check_mark")
        return 0

    try:
        html = fetch(PRODUCT_URL)
    except Exception as e:  # network error, blocked, etc.
        print(f"Could not load page: {e}")
        return 1  # GitHub marks the run failed and emails you if this keeps happening

    status = stock_status(html)
    print(f"Status: {status}")

    if status == "in":
        notify(
            f"IN STOCK: {PRODUCT_NAME}",
            "It's back! Tap to open the page and order 2.",
        )
    elif status == "unknown":
        print("Couldn't tell stock status - the page layout may have changed.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
