import httpx
import respx

from pricewatch.cli import main

PAGE = '<html><body><p class="price_color">£40.00</p></body></html>'


@respx.mock
def test_check_saves_price_and_alerts(tmp_path, capsys, monkeypatch):
    for var in ("TELEGRAM_BOT_TOKEN", "DISCORD_WEBHOOK_URL", "WEBHOOK_URL"):
        monkeypatch.delenv(var, raising=False)
    respx.get("https://shop.example/book").mock(return_value=httpx.Response(200, text=PAGE))
    cfg = tmp_path / "products.yaml"
    cfg.write_text(
        "products:\n  - name: Book\n    url: https://shop.example/book\n    selector: p.price_color\n    target_price: 45\n"
    )
    db = tmp_path / "prices.db"

    assert main(["--db", str(db), "check", "-c", str(cfg)]) == 0
    assert "At or below your target" in capsys.readouterr().out

    assert main(["--db", str(db), "history"]) == 0
    assert "Book" in capsys.readouterr().out


@respx.mock
def test_check_reports_missing_price(tmp_path):
    respx.get("https://shop.example/x").mock(return_value=httpx.Response(200, text="<p>nothing</p>"))
    cfg = tmp_path / "products.yaml"
    cfg.write_text("products:\n  - name: X\n    url: https://shop.example/x\n")
    assert main(["--db", str(tmp_path / "p.db"), "check", "-c", str(cfg)]) == 1
