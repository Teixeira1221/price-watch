from pricewatch.alerts import evaluate
from pricewatch.config import Product


def product(**kw):
    return Product(name="Mouse", url="https://shop.example/mouse", **kw)


def test_target_alert_fires_when_crossing_target():
    alert = evaluate(product(target_price=50), 49.0, previous=60.0, currency="EUR")
    assert alert is not None
    assert "target" in alert.reason
    assert "49.00 EUR" in alert.message()


def test_target_alert_does_not_repeat_while_price_stays_low():
    assert evaluate(product(target_price=50), 45.0, previous=48.0) is None


def test_first_check_below_target_alerts():
    assert evaluate(product(target_price=50), 40.0, previous=None) is not None


def test_drop_percent_alert():
    alert = evaluate(product(drop_percent=10), 80.0, previous=100.0)
    assert alert is not None and "20.0%" in alert.reason


def test_small_drop_is_ignored():
    assert evaluate(product(drop_percent=10), 95.0, previous=100.0) is None


def test_price_increase_never_alerts():
    assert evaluate(product(target_price=50, drop_percent=5), 120.0, previous=100.0) is None
