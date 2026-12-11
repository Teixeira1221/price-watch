# price-watch

[![CI](https://github.com/Teixeira1221/price-watch/actions/workflows/ci.yml/badge.svg)](https://github.com/Teixeira1221/price-watch/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

**Track product prices on any online shop and get a Telegram or Discord alert when they drop.**
It runs for free every day on GitHub Actions, so you don't need a server.

```
$ python -m pricewatch check
✓ Wireless Headphones              129.90 EUR ▼  (json-ld)
✓ Gaming Mouse                      59.99 EUR =  (selector)
🔔 Wireless Headphones: 129.90 EUR
At or below your target of 130.00
Previous: 149.90 EUR
https://shop.example/headphones
```

## Features

- **Works on most shops without setup.** It reads the price from schema.org JSON-LD and Open Graph tags, which most e-commerce sites publish. For other sites, add a CSS selector.
- **Reads European and US price formats:** `1.299,99 €`, `$1,299.99`, `29,90`, `1 299`.
- **Two alert rules:** a target price, and a percentage drop since the last check. A target alert fires once when the price crosses the target, not on every run.
- **Alerts on Telegram, Discord or any webhook**, set up with environment variables.
- **Price history in SQLite**, with export to CSV for Excel or Google Sheets.
- **Runs on a schedule** with GitHub Actions. The history is committed back to the repo.
- **Retries failed requests** and keeps going when one product page fails.

## Quick start

```bash
git clone https://github.com/Teixeira1221/price-watch.git
cd price-watch
pip install -r requirements.txt

cp products.example.yaml products.yaml   # add your products
python -m pricewatch check --dry-run     # test without saving
python -m pricewatch check               # check and save
python -m pricewatch history             # show saved prices
python -m pricewatch export prices.csv   # export to CSV
```

## Configuration

```yaml
products:
  - name: "Wireless Headphones"
    url: "https://shop.example/headphones"
    target_price: 130        # alert at or below this price
    drop_percent: 10         # alert when the price drops 10% since the last check

  - name: "Gaming Mouse"
    url: "https://other-shop.example/mouse"
    selector: ".product .price"   # only needed when the site has no structured data
```

### Alerts

Set any of these environment variables, or add them as **repository secrets** when running on GitHub Actions:

| Variable | Channel |
|---|---|
| `TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID` | Telegram bot ([create one with @BotFather](https://t.me/BotFather)) |
| `DISCORD_WEBHOOK_URL` | Discord channel webhook |
| `WEBHOOK_URL` | Any endpoint that accepts `{"text": "..."}` (Slack, n8n, Make, Zapier) |

## Run it every day for free

1. Fork this repository.
2. Edit `products.yaml`.
3. Add your alert secrets in **Settings → Secrets and variables → Actions**.
4. The **Check prices** workflow runs every day at 07:17 UTC. You can also start it from the **Actions** tab.

## How it finds the price

```
HTML page
   │
   ├─ 1. CSS selector from the config  ──► found? done
   ├─ 2. JSON-LD  (schema.org Offer)   ──► found? done
   └─ 3. Meta tags (product:price:amount, itemprop="price")
```

## Project structure

```
pricewatch/
├── parse.py     # price extraction and number parsing
├── alerts.py    # alert rules (target price, % drop)
├── notify.py    # Telegram / Discord / webhook delivery
├── storage.py   # SQLite history + CSV export
├── config.py    # YAML loading and validation
└── cli.py       # check / history / export commands
tests/           # 31 tests with HTML fixtures and mocked HTTP
```

## Development

```bash
pip install -r requirements-dev.txt
pytest          # run the tests
ruff check .    # lint
```

## Responsible use

Check each site's terms of service and `robots.txt` before tracking it. Keep the check frequency low; once or twice a day is enough for price tracking.

## License

MIT © Gabriel Teixeira
