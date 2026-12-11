from datetime import datetime, timezone

import pytest

from pricewatch.config import ConfigError, load_config
from pricewatch.storage import PriceStore


def test_store_keeps_history_in_order(tmp_path):
    store = PriceStore(tmp_path / "p.db")
    store.add("Mouse", "u", 60.0, "EUR", datetime(2026, 1, 1, tzinfo=timezone.utc))
    store.add("Mouse", "u", 55.0, "EUR", datetime(2026, 1, 2, tzinfo=timezone.utc))
    store.add("Keyboard", "u", 90.0, "EUR", datetime(2026, 1, 2, tzinfo=timezone.utc))

    assert store.last_price("Mouse") == 55.0
    assert store.lowest_price("Mouse") == 55.0
    assert store.last_price("Unknown") is None
    assert [r[1] for r in store.history("Mouse")] == [60.0, 55.0]

    out = tmp_path / "out.csv"
    assert store.export_csv(out) == 3
    assert out.read_text().splitlines()[0] == "product,price,currency,checked_at"


def test_load_config(tmp_path):
    cfg_file = tmp_path / "products.yaml"
    cfg_file.write_text("products:\n  - name: Mouse\n    url: https://shop.example/mouse\n    target_price: 49.9\n")
    cfg = load_config(cfg_file)
    assert cfg.products[0].target_price == 49.9


@pytest.mark.parametrize(
    "content",
    ["products: []", "products:\n  - name: X\n", "products:\n  - name: X\n    url: ftp://x\n"],
)
def test_invalid_config_raises(tmp_path, content):
    cfg_file = tmp_path / "products.yaml"
    cfg_file.write_text(content)
    with pytest.raises(ConfigError):
        load_config(cfg_file)
