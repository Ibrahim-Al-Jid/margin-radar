# How the numbers are made

## Data

Four CSVs from the public Olist Brazilian e-commerce dataset, downloaded from
`https://github.com/olist/work-at-olist-data/tree/master/datasets`:

| File | What it is used for |
| --- | --- |
| `olist_order_items_dataset.csv` | one row per item in an order: `price`, `freight_value`, product, seller |
| `olist_products_dataset.csv` | category and weight of each product |
| `olist_orders_dataset.csv` | order status and purchase time |
| `product_category_name_translation.csv` | Portuguese to English category names |
| `olist_order_payments_dataset.csv` | what the customer actually paid, used only to check the freight field |

`data/source.json` pins the SHA-256 of every file. `margin-radar fetch-data`
downloads them and `margin-radar verify` re-checks the hashes, so a run can
prove it read the same bytes as the numbers in this repository. The CSVs are
not committed.

## The metric

```
net = price - freight
```

`price` is what the customer paid for the item on that line. `freight_value` is
the freight recorded on the same line. No other cost exists in the dataset, and
nothing in the code invents one. "Net" here means revenue after recorded
freight; it is not profit and is never described as profit.

All money is handled as integer cents (`margin_radar/money.py`), so tens of
thousands of lines add up exactly and a losing row is decided by an exact
comparison, not by a float tolerance.

## Which rows are counted

By default the analysis drops line items whose order status is `canceled` or
`unavailable`: those lines carry a price but never became a sale. The report
prints how many lines were dropped and why. `--include-canceled` keeps them.

Everything else stays, including lines on orders that are still in transit. An
item whose product row or order row is missing keeps its money and is labelled
`unknown` rather than silently dropped.

## Aggregation

Per product and per category, over the line items in scope:

| Column | Definition |
| --- | --- |
| `units` | number of line items |
| `orders` | distinct orders |
| `revenue` | sum of `price` |
| `freight` | sum of `freight_value` |
| `net` | revenue - freight |
| `net_margin_pct` | net / revenue x 100 |
| `freight_share_pct` | freight / revenue x 100 |
| `avg_price`, `avg_freight` | revenue and freight per unit |
| `unit_freight_cents` | average freight carried by one unit |

## Loss detectors

Three different questions, reported separately:

1. **Line items that lose money**: `price < freight` on a single line.
2. **Products that lose money in total**: summed over all their units,
   `freight > revenue`.
3. **Categories that lose money in total**: the same at category level.

A fourth flag catches lines that still make money but give at least half of the
price to freight (`thin`), and a fifth catches freight at 30% or more
(`watch`). Thresholds are constants in `margin_radar/losses.py`.

## The price a row needs

For one unit with recorded freight `F`:

- breakeven (net exactly zero): `P = F`
- clearing a target net margin `m`: `P = F / (1 - m)`

That is exact arithmetic on recorded freight, not an estimate of cost. With the
default target margin of 20%, a unit carrying R$ 15.68 of freight needs
R$ 19.60 to clear 20%, and R$ 19.90 once rounded to a price a shop can actually
put on a tag.

The suggested price point is the smallest price at or above the target that
ends in `.90`. The exact breakeven and target stay in their own columns, so the
rounding never hides the real number.

## Reproducibility

Nothing is random. The same CSVs produce the same report, the same CSVs and the
same dashboard. Tests cover the money helpers, the join, the aggregation, every
detector, the breakeven maths, the report writer, the dashboard and the full
dataset (see `tests/`).

The full-dataset tests check that the totals equal direct sums over the raw CSV,
that the loss count equals a direct count of `freight > price`, that every
pinned hash matches, and that payments reconcile to price plus freight.

## Data quirks worth knowing

- The two edge months, 2016-12 and 2018-09, hold one line each; the month table
  is only meaningful from 2017-01 to 2018-08.
- Freight does not scale linearly with weight in this dataset; it is whatever
  was recorded, per item.
- Multi-item orders have freight split per item, so a basket can be fine while
  one of its lines loses money.
