"""Margin Radar: where a catalog loses money, measured only on recorded costs.

The dataset records two money fields per order line: what the customer paid
(``price``) and the freight charged on that line (``freight_value``). It records
no purchase cost, so every number here is revenue net of freight. Nothing in
this package invents a cost that the data does not contain.
"""

__version__ = "0.1.0"
