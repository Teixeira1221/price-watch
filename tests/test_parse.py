from pathlib import Path

import pytest

from pricewatch.parse import detect_currency, extract_price, parse_price

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("1.299,99 €", 1299.99),
        ("$1,299.99", 1299.99),
        ("29,90", 29.90),
        ("€ 49.99", 49.99),
        ("1 299", 1299.0),
        ("1,299", 1299.0),
        ("12.500", 12500.0),
        ("1.234.567,80", 1234567.80),
        ("Preço: 19,99€", 19.99),
        ("£51.77", 51.77),
    ],
)
def test_parse_price_formats(text, expected):
    assert parse_price(text) == expected


@pytest.mark.parametrize("text", ["", "Out of stock", None])
def test_parse_price_returns_none_without_number(text):
    assert parse_price(text) is None


def test_detect_currency():
    assert detect_currency("59,99 €") == "EUR"
    assert detect_currency("R$ 10") == "BRL"
    assert detect_currency("Price: 10 USD") == "USD"
    assert detect_currency("10") is None


def test_extract_from_jsonld_graph():
    result = extract_price((FIXTURES / "jsonld_product.html").read_text())
    assert result.price == 129.90
    assert result.currency == "EUR"
    assert result.source == "json-ld"


def test_extract_from_meta_tags():
    result = extract_price((FIXTURES / "meta_product.html").read_text())
    assert (result.price, result.currency, result.source) == (1299.0, "EUR", "meta")


def test_extract_with_selector_ignores_broken_jsonld():
    result = extract_price((FIXTURES / "selector_product.html").read_text(), selector=".price")
    assert (result.price, result.currency, result.source) == (59.99, "EUR", "selector")


def test_extract_returns_none_when_no_price():
    assert extract_price("<html><body><p>Hello</p></body></html>") is None
