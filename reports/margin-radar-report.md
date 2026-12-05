# Margin Radar report

Real Olist data, 2016-09 to 2018-09. Every number below is price minus the freight recorded
on the same line. The dataset records no purchase cost, so nothing here guesses one.

## The catalog

| Metric                          | Value                |
|---------------------------------|----------------------|
| Line items analysed             | 112,101              |
| Orders                          | 98,199               |
| Products                        | 32,729               |
| Categories                      | 74                   |
| Revenue (sum of item price)     | R$ 13,494,400.74     |
| Freight recorded on those lines | R$ 2,245,816.19      |
| Net (price - freight)           | R$ 11,248,584.55     |
| Net as a share of price         | 83.4%                |
| Average item price / freight    | R$ 120.38 / R$ 20.03 |

## Where money is lost

| Finding                                                       | Value                  |
|---------------------------------------------------------------|------------------------|
| Line items that lose money (freight above price)              | 4,100 (3.7%)           |
| Money those lines take in                                     | R$ 72,293.46           |
| Freight on those lines                                        | R$ 99,753.76           |
| Net on those lines                                            | -R$ 27,460.30          |
| Products losing money in total                                | 1,201 of 32,729 (3.7%) |
| Categories losing money in total                              | 0 of 74                |
| Line items that keep less than half their price after freight | 14,815 (13.2%)         |
| Net recovered if every losing product is priced at breakeven  | R$ 16,708.30           |

## Products that lose money

Ranked by total net. "Breakeven" is the average freight per unit, which is exactly
the price at which that unit stops losing. "Target" is the price that clears a
20% net margin; "price point" rounds it up to a .90 price.

| Product                          | Category               | Units | Avg price | Avg freight | Net        | Breakeven | Target    | Price point |
|----------------------------------|------------------------|-------|-----------|-------------|------------|-----------|-----------|-------------|
| bc3c6d2a621414f2e1df7a8a32a2828e | signaling_and_security | 6     | R$ 175.00 | R$ 299.16   | -R$ 744.96 | R$ 299.16 | R$ 373.95 | R$ 374.90   |
| 7ce94ab189134e2d3c05f496d635419c | electronics            | 106   | R$ 13.65  | R$ 15.68    | -R$ 215.30 | R$ 15.68  | R$ 19.60  | R$ 19.90    |
| b60856ce32d90658dbf99b9485327c25 | electronics            | 26    | R$ 9.00   | R$ 15.03    | -R$ 156.66 | R$ 15.03  | R$ 18.78  | R$ 18.90    |
| d2085f7e0f9533605386960fc7e987ec | garden_tools           | 45    | R$ 12.82  | R$ 16.18    | -R$ 150.96 | R$ 16.18  | R$ 20.22  | R$ 20.90    |
| 91b08d34d0ba4db44da2dc382867ba49 | telephony              | 31    | R$ 10.97  | R$ 15.56    | -R$ 142.34 | R$ 15.56  | R$ 19.46  | R$ 19.90    |
| e00a60cd14eb7299be9e8ad1dfe1c578 | furniture_decor        | 1     | R$ 74.90  | R$ 215.43   | -R$ 140.53 | R$ 215.43 | R$ 269.29 | R$ 269.90   |
| 5dbf50af9485478b933f1028e108640d | electronics            | 12    | R$ 5.82   | R$ 16.54    | -R$ 128.66 | R$ 16.54  | R$ 20.68  | R$ 20.90    |
| c1e4bd7e1144f99ac576aedc324a5cb3 | garden_tools           | 1     | R$ 144.00 | R$ 269.00   | -R$ 125.00 | R$ 269.00 | R$ 336.25 | R$ 336.90   |
| b756577e274d3a4793fc27209d7072db | health_beauty          | 14    | R$ 10.99  | R$ 19.12    | -R$ 113.78 | R$ 19.12  | R$ 23.90  | R$ 23.90    |
| 8509049c56caff468e3f35c4eefb6035 | housewares             | 7     | R$ 11.50  | R$ 27.73    | -R$ 113.58 | R$ 27.73  | R$ 34.66  | R$ 34.90    |
| 6cb48625a007f38d7a62a62cccc90f76 | sports_leisure         | 2     | R$ 25.20  | R$ 78.46    | -R$ 106.52 | R$ 78.46  | R$ 98.08  | R$ 98.90    |
| 2083a6feb4bbb31f6abc92fc24e468c0 | telephony              | 26    | R$ 6.92   | R$ 10.95    | -R$ 104.65 | R$ 10.95  | R$ 13.69  | R$ 13.90    |
| d84339772d824505b7f19e647f373ec3 | cool_stuff             | 4     | R$ 10.99  | R$ 37.04    | -R$ 104.20 | R$ 37.04  | R$ 46.30  | R$ 46.90    |
| 51f876eb62be778c757503cf7f8a3b74 | health_beauty          | 32    | R$ 10.14  | R$ 13.18    | -R$ 97.22  | R$ 13.18  | R$ 16.48  | R$ 16.90    |
| b6e406be1aa00db8be5dd3ec6b524d4d | furniture_decor        | 1     | R$ 69.90  | R$ 167.05   | -R$ 97.15  | R$ 167.05 | R$ 208.81 | R$ 208.90   |

## Categories

No category loses money in total. The weakest margins among categories with at
least 50 units:

| Category                                | Units | Revenue       | Net           | Net margin | Freight share | Status  |
|-----------------------------------------|-------|---------------|---------------|------------|---------------|---------|
| christmas_supplies                      | 152   | R$ 8,787.83   | R$ 5,566.47   | 63.3%      | 36.7%         | watch   |
| signaling_and_security                  | 199   | R$ 21,509.23  | R$ 15,001.41  | 69.7%      | 30.3%         | watch   |
| food_drink                              | 276   | R$ 15,119.48  | R$ 10,630.86  | 70.3%      | 29.7%         | healthy |
| electronics                             | 2,755 | R$ 157,079.54 | R$ 110,742.31 | 70.5%      | 29.5%         | healthy |
| dvds_blu_ray                            | 62    | R$ 4,559.49   | R$ 3,314.61   | 72.7%      | 27.3%         | healthy |
| furniture_living_room                   | 501   | R$ 68,638.56  | R$ 50,719.82  | 73.9%      | 26.1%         | healthy |
| kitchen_dining_laundry_garden_furniture | 279   | R$ 46,070.37  | R$ 34,234.98  | 74.3%      | 25.7%         | healthy |
| drinks                                  | 378   | R$ 22,378.71  | R$ 16,656.67  | 74.4%      | 25.6%         | healthy |
| office_furniture                        | 1,690 | R$ 273,580.70 | R$ 205,088.38 | 75.0%      | 25.0%         | healthy |
| food                                    | 509   | R$ 29,243.51  | R$ 21,990.24  | 75.2%      | 24.8%         | healthy |
| furniture_decor                         | 8,298 | R$ 727,465.05 | R$ 554,570.07 | 76.2%      | 23.8%         | healthy |
| housewares                              | 6,915 | R$ 626,825.80 | R$ 480,695.42 | 76.7%      | 23.3%         | healthy |
| furniture_bedroom                       | 109   | R$ 20,028.78  | R$ 15,396.55  | 76.9%      | 23.1%         | healthy |
| books_technical                         | 267   | R$ 19,096.06  | R$ 14,813.00  | 77.6%      | 22.4%         | healthy |
| telephony                               | 4,527 | R$ 322,342.64 | R$ 251,379.26 | 78.0%      | 22.0%         | healthy |

## Price points, in full

Every product flagged losing, thin or watch is in `price-guidance.csv`, with its
breakeven, its target-margin price and a retail price point. There are
12,028 flagged products.

## Month by month

| Month   | Units | Revenue         | Net margin | Freight share |
|---------|-------|-----------------|------------|---------------|
| 2017-10 | 5,300 | R$ 660,179.62   | 84.1%      | 15.9%         |
| 2017-11 | 8,626 | R$ 1,003,862.14 | 83.1%      | 16.9%         |
| 2017-12 | 6,300 | R$ 742,183.79   | 83.8%      | 16.2%         |
| 2018-01 | 8,173 | R$ 945,456.29   | 83.4%      | 16.6%         |
| 2018-02 | 7,597 | R$ 837,895.43   | 83.0%      | 17.0%         |
| 2018-03 | 8,195 | R$ 981,051.06   | 82.5%      | 17.5%         |
| 2018-04 | 7,957 | R$ 993,592.98   | 83.6%      | 16.4%         |
| 2018-05 | 7,898 | R$ 992,871.75   | 84.6%      | 15.4%         |
| 2018-06 | 7,060 | R$ 863,265.53   | 81.8%      | 18.2%         |
| 2018-07 | 7,039 | R$ 878,044.27   | 81.6%      | 18.4%         |
| 2018-08 | 7,216 | R$ 848,860.10   | 82.5%      | 17.5%         |
| 2018-09 | 1     | R$ 145.00       | 85.2%      | 14.8%         |

## What the cost proxy is

Across the 98,665 orders that appear in both the item table and the payments table, the amount paid equals item price plus freight to the cent in 99.63% of them. So in this dataset freight is money the customer paid on top of the item price; it is the only cost-like figure recorded, and this project treats it as the cost per line. The dataset does not say whether the seller absorbs the carrier's charge or passes it on, so read net as *price after freight*, never as profit.

## Reproducing this

Data files (SHA-256 prefixes):

| File                                  | SHA-256      |
|---------------------------------------|--------------|
| olist_order_items_dataset.csv         | 4f6abdbbc940 |
| olist_products_dataset.csv            | 3e6569628a17 |
| olist_orders_dataset.csv              | 8df58ef3d2d7 |
| product_category_name_translation.csv | a81f0d1f27b2 |
| olist_order_payments_dataset.csv      | 61674868ed7b |

Excluded line items (orders that never became a sale): canceled: 542, unavailable: 7.

```
python3 -m pip install -r requirements.txt
python3 -m margin_radar.cli demo
```

`demo` downloads the pinned files, verifies their SHA-256, and rebuilds this
report, the CSV extracts and the dashboard.
