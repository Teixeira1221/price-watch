"""Load and validate the products file."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


class ConfigError(ValueError):
    pass


@dataclass
class Product:
    name: str
    url: str
    target_price: float | None = None
    selector: str | None = None
    drop_percent: float | None = None  # alert when price drops this % vs. last check


@dataclass
class Config:
    products: list[Product] = field(default_factory=list)
    user_agent: str = "price-watch/1.0 (+https://github.com/Teixeira1221/price-watch)"
    timeout: float = 20.0


def load_config(path: str | Path) -> Config:
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"Config file not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    products = []
    for i, raw in enumerate(data.get("products", []), start=1):
        if not isinstance(raw, dict) or not raw.get("name") or not raw.get("url"):
            raise ConfigError(f"Product #{i} needs at least 'name' and 'url'")
        if not str(raw["url"]).startswith(("http://", "https://")):
            raise ConfigError(f"Product '{raw['name']}' has an invalid URL: {raw['url']}")
        products.append(
            Product(
                name=str(raw["name"]),
                url=str(raw["url"]),
                target_price=_opt_float(raw.get("target_price")),
                selector=raw.get("selector"),
                drop_percent=_opt_float(raw.get("drop_percent")),
            )
        )
    if not products:
        raise ConfigError("No products configured")

    settings = data.get("settings", {}) or {}
    cfg = Config(products=products)
    cfg.user_agent = settings.get("user_agent", cfg.user_agent)
    cfg.timeout = float(settings.get("timeout", cfg.timeout))
    return cfg


def _opt_float(value) -> float | None:
    return None if value is None else float(value)
