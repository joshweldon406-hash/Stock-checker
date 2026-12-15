#!/usr/bin/env python3
"""
Multi-store stock checker for the Springfield SAINT 9mm 32rd mag (ARS6032).

Every run it loads each store's product page, works out whether it's in stock,
and sends a push alert to your phone (free ntfy app) for each store that has it.

Setting (GitHub secret):
  NTFY_TOPIC - your private ntfy topic name
"""

import os
import re
import sys
import urllib.request

PRODUCT_NAME = "Springfield 9mm 32rd mag (ARS6032)"
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()

# Each store: page to watch, text that means OUT of stock, text that means IN stock.
# Text is matched case-insensitively. Store meta tags / structured data are checked first
# when a store has them.
STORES = [
    {
        "name": "Springfield",
        "url": "https://store.springfield-armory.com/saint-9mm-carbine-32-rnd-magazine",
        "out": ["notify me when avai", "out of stock"],
        "in": [],  # relies on the page's availability meta tag
    },
    {
        "name": "GritrSports",
        "url": "https://gritrsports.com/springfield-armory-saint-9mm-32rd-magazine-ars6032",
        "out": ["out of stock"],
        "in": [],  # relies on the page's availability meta tag
    },
    {
        "name": "Sportsman's Warehouse",
        "url": (
            "https://www.sportsmans.com/shooting-gear-gun-supplies/gun-parts-accessories/"
            "gun-parts-magazines/magazines-clips/rifle-magazines/springfield-armory-colt-pattern-"
            "black-saint-victor-9mm-luger-carbine-rifle-magazine-32-rounds/p/1797238"
        ),
        "out": ["notify me when in stock online"],
        "in": ["add to cart"],
    },
    {
        "name": "EuroOptic",
        "url": "https://www.eurooptic.com/springfield-armory-saint-gear-9mm-32rd-black-magazine-ars6032-ars6032-sa",
        # EuroOptic shows "Add to cart" even when out of stock (backorder), so only
        # the out-of-stock sentence decides it.
        "out": ["currently out of stock"],
        "in": ["add to cart"],
    },
    {
        "name": "Palmetto State Armory",
        "url": "https://palmettostatearmory.com/springfield-armory-32rds-9mm-magazine-black-ars6032.html",
        # PSA shows "Add to Cart" on related products, so use its own stock wording.
        "out": ["out of stock online"],
        "in": ["in stock online"],
    },
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}

OUT_WORDS = ("oos", "outofstock", "out of stock", "soldout", "sold out", "discontinued", "backorder")
IN_WORDS = ("instock", "in stock", "limitedavailability", "onlineonly")


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def structured_availability(html: str):
    """The main product's availability from meta tags or the first schema.org value."""
    for m in re.finditer(
        r'<meta[^>]+(?:property|name)=["\'](?:og|product):availability["\'][^>]*>', html, re.I
    ):
        c = re.search(r'content=["\']([^"\']+)', m.group(0), re.I)
        if c:
            return c.group(1).lower()
    m = re.search(r'"availability"\s*:\s*"([^"]+)"', html, re.I)
    if m:
        return m.group(1).lower().rsplit("/", 1)[-1]
    return None


def stock_status(html: str, out_markers=(), in_markers=()) -> str:
    """Return 'in', 'out', or 'unknown'."""
    s = structured_availability(html)
    if s:
        if any(w in s for w in OUT_WORDS):
            return "out"
        if any(w in s for w in IN_WORDS):
            return "in"
    low = re.sub(r"\s+", " ", html.lower())
    if any(m in low for m in out_markers):
        return "out"
    if any(m in low for m in in_markers):
        return "in"
    return "unknown"


def notify(title: str, message: str, click: str = "", priority: str = "urgent", tags: str = "rotating_light") -> None:
    if not NTFY_TOPIC:
        print("  NTFY_TOPIC not set - skipping phone alert")
        return
    headers = {"Title": title, "Priority": priority, "Tags": tags}
    if click:
        headers["Click"] = click
    req = urllib.request.Request(
        f"https://ntfy.sh/{NTFY_TOPIC}", data=message.encode("utf-8"), headers=headers, method="POST"
    )
    urllib.request.urlopen(req, timeout=30).read()
    print("  Alert sent")


def main() -> int:
    if "--test-alert" in sys.argv:
        notify("Test alert", "Your stock checker can reach your phone.", priority="default", tags="white_check_mark")
        return 0

    problems = 0
    for store in STORES:
        try:
            html = fetch(store["url"])
            status = stock_status(html, store["out"], store["in"])
        except Exception as e:
            status = f"error ({e})"
        print(f"{store['name']}: {status}")

        if status == "in":
            try:
                notify(
                    f"IN STOCK at {store['name']}",
                    f"{PRODUCT_NAME} is available. Tap to open the page and order 2.",
                    click=store["url"],
                )
            except Exception as e:
                print(f"  Alert failed: {e}")
                problems += 1
        elif status != "out":
            problems += 1

    # Only mark the run failed (GitHub emails you) if no store could be read at all.
    if problems == len(STORES):
        print("Couldn't read any store - check the log.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
