"""Command-line interface.

python -m pricewatch check   [-c products.yaml] [--db data/prices.db] [--dry-run]
python -m pricewatch history [--product NAME]
python -m pricewatch export  prices.csv
"""

from __future__ import annotations

import argparse
import logging
import sys
import time

import httpx

from . import __version__
from .alerts import evaluate
from .config import ConfigError, load_config
from .notify import send
from .parse import extract_price
from .storage import PriceStore

log = logging.getLogger("pricewatch")


def fetch(client: httpx.Client, url: str, retries: int = 2) -> str:
    for attempt in range(retries + 1):
        try:
            resp = client.get(url, follow_redirects=True)
            resp.raise_for_status()
            return resp.text
        except httpx.HTTPError:
            if attempt == retries:
                raise
            time.sleep(2**attempt)
    raise RuntimeError("unreachable")


def cmd_check(args) -> int:
    cfg = load_config(args.config)
    store = PriceStore(args.db)
    failures = 0
    headers = {"User-Agent": cfg.user_agent, "Accept-Language": "en,pt;q=0.8"}

    with httpx.Client(headers=headers, timeout=cfg.timeout) as client:
        for product in cfg.products:
            try:
                html = fetch(client, product.url)
            except httpx.HTTPError as exc:
                log.error("✗ %s: could not load page (%s)", product.name, exc)
                failures += 1
                continue

            result = extract_price(html, product.selector)
            if result is None:
                log.error("✗ %s: price not found — add a 'selector' for this site", product.name)
                failures += 1
                continue

            previous = store.last_price(product.name)
            alert = evaluate(product, result.price, previous, result.currency)
            if not args.dry_run:
                store.add(product.name, product.url, result.price, result.currency)

            trend = "" if previous is None else (" ▼" if result.price < previous else " ▲" if result.price > previous else " =")
            log.info("✓ %-30s %10.2f %s%s  (%s)", product.name, result.price, result.currency or "", trend, result.source)

            if alert:
                print(alert.message())
                if not args.dry_run:
                    send(alert.message())

    store.close()
    return 1 if failures == len(cfg.products) else 0


def cmd_history(args) -> int:
    store = PriceStore(args.db)
    rows = store.history(args.product)
    if not rows:
        print("No history yet. Run `python -m pricewatch check` first.")
    for product, price, currency, when in rows:
        print(f"{when}  {product:<30} {price:>10.2f} {currency or ''}")
    return 0


def cmd_export(args) -> int:
    count = PriceStore(args.db).export_csv(args.output)
    print(f"Exported {count} rows to {args.output}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pricewatch", description="Track product prices and get alerts.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--db", default="data/prices.db", help="SQLite database path")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Check all products now")
    p_check.add_argument("-c", "--config", default="products.yaml")
    p_check.add_argument("--dry-run", action="store_true", help="Do not save prices or send alerts")
    p_check.set_defaults(func=cmd_check)

    p_hist = sub.add_parser("history", help="Show the saved price history")
    p_hist.add_argument("--product")
    p_hist.set_defaults(func=cmd_history)

    p_exp = sub.add_parser("export", help="Export history to CSV")
    p_exp.add_argument("output")
    p_exp.set_defaults(func=cmd_export)

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        return args.func(args)
    except ConfigError as exc:
        log.error("Config error: %s", exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
