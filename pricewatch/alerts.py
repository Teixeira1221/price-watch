"""Decide when a price change is worth an alert."""

from __future__ import annotations

from dataclasses import dataclass

from .config import Product


@dataclass(frozen=True)
class Alert:
    product: Product
    price: float
    previous: float | None
    currency: str | None
    reason: str

    def message(self) -> str:
        cur = f" {self.currency}" if self.currency else ""
        lines = [f"🔔 {self.product.name}: {self.price:.2f}{cur}", self.reason]
        if self.previous is not None:
            lines.append(f"Previous: {self.previous:.2f}{cur}")
        lines.append(self.product.url)
        return "\n".join(lines)


def evaluate(product: Product, price: float, previous: float | None, currency: str | None = None) -> Alert | None:
    """Return an Alert if the new price hits the target or drops enough, else None.

    The target alert fires only when the price *crosses* the target, so you are not
    spammed on every run while the price stays low.
    """
    if product.target_price is not None and price <= product.target_price:
        if previous is None or previous > product.target_price:
            return Alert(product, price, previous, currency, f"At or below your target of {product.target_price:.2f}")

    if product.drop_percent and previous and price < previous:
        drop = (previous - price) / previous * 100
        if drop >= product.drop_percent:
            return Alert(product, price, previous, currency, f"Dropped {drop:.1f}% since last check")
    return None
