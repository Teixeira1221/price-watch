"""Price extraction from raw HTML.

Strategy, in order of reliability:
1. A CSS selector given in the config.
2. schema.org Product data in JSON-LD (used by most e-commerce sites).
3. Open Graph / microdata meta tags (``product:price:amount``, ``itemprop=price``).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from bs4 import BeautifulSoup

_NUMBER = re.compile(r"\d[\d.,\s ]*")
_CURRENCY_SYMBOLS = {"€": "EUR", "$": "USD", "£": "GBP", "R$": "BRL"}


@dataclass(frozen=True)
class PriceResult:
    price: float
    currency: str | None
    source: str  # "selector" | "json-ld" | "meta"


def parse_price(text: str) -> float | None:
    """Turn a human price string into a float.

    Handles European and US formats::

        "1.299,99 €" -> 1299.99
        "$1,299.99"  -> 1299.99
        "29,90"      -> 29.9
        "1 299"      -> 1299.0
    """
    if text is None:
        return None
    match = _NUMBER.search(str(text))
    if not match:
        return None
    raw = re.sub(r"[\s\u00a0]", "", match.group()).rstrip(".,")
    if not raw:
        return None

    if "." in raw and "," in raw:
        # Both separators present: the right-most one is the decimal separator.
        decimal = "." if raw.rfind(".") > raw.rfind(",") else ","
        thousands = "," if decimal == "." else "."
        raw = raw.replace(thousands, "").replace(decimal, ".")
    else:
        sep = "," if "," in raw else "." if "." in raw else None
        if sep:
            groups = raw.split(sep)
            # "1,299" / "1.234.567" are thousands groups; "29,90" / "49.99" are decimals.
            is_thousands = len(groups) > 2 or len(groups[-1]) == 3
            raw = raw.replace(sep, "") if is_thousands else raw.replace(sep, ".")
    try:
        return round(float(raw), 2)
    except ValueError:
        return None


def detect_currency(text: str) -> str | None:
    for symbol, code in sorted(_CURRENCY_SYMBOLS.items(), key=lambda kv: -len(kv[0])):
        if symbol in text:
            return code
    match = re.search(r"\b(EUR|USD|GBP|BRL)\b", text)
    return match.group(1) if match else None


def _iter_jsonld(soup: BeautifulSoup):
    for node in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(node.string or node.get_text() or "null")
        except json.JSONDecodeError:
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                yield item
                stack.extend(v for k, v in item.items() if k in ("@graph", "offers", "mainEntity"))


def _from_jsonld(soup: BeautifulSoup) -> PriceResult | None:
    for item in _iter_jsonld(soup):
        types = item.get("@type", "")
        types = types if isinstance(types, list) else [types]
        if not any(t in ("Offer", "AggregateOffer") for t in types):
            continue
        value = item.get("price", item.get("lowPrice"))
        price = parse_price(str(value)) if value is not None else None
        if price is not None:
            return PriceResult(price, item.get("priceCurrency"), "json-ld")
    return None


def _from_meta(soup: BeautifulSoup) -> PriceResult | None:
    candidates = [
        ('meta[property="product:price:amount"]', 'meta[property="product:price:currency"]'),
        ('meta[property="og:price:amount"]', 'meta[property="og:price:currency"]'),
        ('[itemprop="price"]', '[itemprop="priceCurrency"]'),
    ]
    for price_sel, cur_sel in candidates:
        node = soup.select_one(price_sel)
        if node is None:
            continue
        value = node.get("content") or node.get_text(strip=True)
        price = parse_price(value or "")
        if price is not None:
            cur = soup.select_one(cur_sel)
            currency = (cur.get("content") or cur.get_text(strip=True)) if cur else None
            return PriceResult(price, currency, "meta")
    return None


def extract_price(html: str, selector: str | None = None) -> PriceResult | None:
    """Find the product price in an HTML page. Returns ``None`` when nothing is found."""
    soup = BeautifulSoup(html, "lxml")
    if selector:
        node = soup.select_one(selector)
        if node is not None:
            text = node.get("content") or node.get_text(" ", strip=True)
            price = parse_price(text)
            if price is not None:
                return PriceResult(price, detect_currency(text), "selector")
    return _from_jsonld(soup) or _from_meta(soup)
