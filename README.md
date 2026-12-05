# Margin Radar

Margin Radar takes a real e-commerce catalog and shows where money goes out instead of in. It reads the price recorded on each order line, subtracts the freight recorded on that same line, and reports the products and categories that come out negative, with the price each one needs to stop losing.

It runs on the public [Olist Brazilian e-commerce dataset](https://github.com/olist/work-at-olist-data/tree/master/datasets): 99,441 orders placed between September 2016 and October 2018. Free data, no key, no account, no paid service.

[العربية](README.ar.md)

![The Margin Radar dashboard](docs/dashboard.png)

## What it measures

Every order line in the dataset carries two money fields: `price`, what the customer paid for the item, and `freight_value`, the freight recorded on that line. The dataset records no purchase cost anywhere.

So the metric is `net = price - freight`: the money left after the freight recorded on the line. It is not profit, and nothing here calls it profit. When a line's freight is larger than its price, that line loses money, and the report says so.

## What was messy in the real data

- **549 line items belong to orders that never became a sale.** 542 are on canceled orders and 7 on orders whose items went unavailable. They still carry a price, so they would inflate revenue. They are dropped by default and counted in the report.
- **610 of 32,951 products have no category.** They are grouped as `unknown` instead of being dropped or hidden.
- **Two categories are missing from the translation file** (`pc_gamer` and `portateis_cozinha_e_preparadores_de_alimentos`). They keep readable names instead of turning into `unknown`.
- **383 line items record zero freight**, and freight does not scale with weight in any simple way. The analysis uses what is recorded and models nothing.
- **222 products never sold a unit** in the period: 32,951 in the catalog, 32,729 with sales.
- **9,803 orders have more than one item**, and freight is recorded per item, not per order. One line can lose money inside a basket that is fine.
- **The freight field's direction is not documented.** The payments table settles part of it: for 99.63% of the 98,665 orders that appear in both tables, the amount paid equals item price plus freight to the cent. So freight is money the customer paid on top of the item price. Whether the seller absorbs the carrier's charge is not recorded, which is why freight is treated as the cost proxy and not as a measured cost.

## What it found

| | |
| --- | --- |
| Line items analysed | 112,101 across 98,199 orders |
| Revenue | R$ 13,494,400.74 |
| Freight recorded on those lines | R$ 2,245,816.19 (16.6% of price) |
| Net after freight | R$ 11,248,584.55 (83.4% of price) |
| Line items that lose money | 4,100 (3.7% of lines), net -R$ 27,460.30 |
| Products that lose money in total | 1,201 of 32,729 (3.7%), net -R$ 16,708.30 |
| Money recovered by pricing those products at breakeven | R$ 16,708.30 |
| Line items that keep less than half their price | 14,815 (13.2%) |
| Categories that lose money in total | 0 of 74 |

The total is small next to the catalog. What matters is which rows: the loss sits in cheap items where freight does not shrink with the item. The worst product is an electronics item that sold 106 units at an average R$ 13.65 with R$ 15.68 of freight on each, losing R$ 215.30. Next to it, a security product sold 6 units at R$ 175.00 with R$ 299.16 of freight each.

At category level nothing is negative, which is the point of looking at products: the aggregate hides the rows. The weakest margins are `christmas_supplies` at 63.3%, `signaling_and_security` at 69.7% and `food_drink` at 70.3%, against 83.4% for the catalog as a whole.

Each losing product gets three numbers: the breakeven price where it stops losing, the price that clears a 20% net margin, and a suggested price point that rounds that up to a tag ending in .90.

## What the tool produces

- `reports/margin-radar-report.md`: the written report. Headline numbers, the worst products with their price points, the weakest categories, month by month.
- `reports/dashboard.html`: one self-contained page, no server and no internet needed. The category table, the product table with loss rows in red, search, sort and paging, and the losing lines.
- `reports/products.csv`, `reports/categories.csv`, `reports/loss-lines.csv`, `reports/price-guidance.csv`, `reports/summary.json`: the same numbers as data, in reais.
- A CLI for the same views in the terminal.

## Quick start

```bash
python3 -m pip install -r requirements.txt
python3 -m margin_radar.cli fetch-data     # downloads and verifies the CSVs
python3 -m margin_radar.cli demo           # report, CSVs and dashboard in one go
```

`make demo` does the same thing. Then open `reports/dashboard.html`.

The dataset is not committed. `data/source.json` pins the SHA-256 of every file, and `margin-radar verify` re-checks them, so a run proves it read the same bytes as the numbers above.

## In the terminal

```bash
margin-radar categories                 # weakest net margin first
margin-radar products --status losing   # products that lose money
margin-radar losses --limit 25          # the line items themselves
margin-radar breakeven --limit 10       # what each losing product needs to charge
```

## The repository

```
margin_radar/
  load.py         reads the CSVs and joins them into one line-item frame
  money.py        integer-cent arithmetic and formatting
  metrics.py      revenue, freight and net per line, product and category
  losses.py       the loss detectors, breakeven and price points
  report.py       the markdown report, the summary and the CSV extracts
  dashboard.py    the self-contained HTML page
  audit.py        the payments reconciliation check
  fetch.py        pinned download, stdlib only
  cli.py          the command line
tests/            53 tests, including full-dataset checks against the raw CSV
  fixtures/       three real orders copied out of the dataset
reports/          generated output, committed so the results can be read without running anything
docs/             method and limits
scripts/demo.sh   clean checkout to report in one command
data/source.json  the pinned dataset
```

## Read this before trusting a number

`docs/methodology.md` has the definitions and the exact maths. `docs/limitations.md` is the honest list: no purchase cost in the data, freight as a proxy with its direction unresolved, no fees, taxes, ads or returns, one marketplace, 2016 to 2018, and a basket effect that a line-level detector cannot see.

## Tests

```bash
make test
```

The suite covers the money helpers, the join, the aggregation, every detector, the breakeven maths, the report writer and the dashboard. The full-dataset tests check totals against direct sums over the raw CSV, the loss count against a direct count, the pinned hashes, and the payments reconciliation. They skip themselves if the data has not been fetched.

## License

MIT, copyright 2026 Ibrahim Hamdy. See [LICENSE](LICENSE).
