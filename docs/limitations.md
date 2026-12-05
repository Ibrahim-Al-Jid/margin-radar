# What this cannot tell you

Read this before using a number from the report.

## There is no purchase cost in the data

The dataset records what the customer paid and what was charged for freight. It
records nothing about what the seller paid for the goods. So `price - freight`
cannot say whether a product is profitable: a product can look healthy here and
still lose money once the goods cost is counted, and a product flagged as losing
can still be profitable if its goods cost is low.

Margin Radar never invents a purchase cost. If a cost column existed, the same
machinery would take it as the cost input instead of freight.

## Freight is a proxy, and its direction is not documented

The field is called `freight_value` and the dataset description says only "item
freight value". It does not say whether this is the freight charged to the
customer or the freight the seller paid the carrier.

What the data does show: for 99.63% of the 98,665 orders that appear in both the
item table and the payments table, the amount paid equals item price plus
freight to the cent. So freight was money collected from the customer, on top of
the item price.

That means two readings are possible, and this project can only be honest about
both:

- If the seller passes freight through and pays the carrier roughly the same
  amount, then `price - freight` is the money the seller keeps for the goods,
  and a line where freight exceeds price is a line where the seller collects
  less for the goods than for shipping.
- If the seller absorbs the carrier's charge and the field is only a billed
  amount, then `price - freight` overstates what the seller keeps.

What would settle it: the seller's carrier invoices, which are not public.
Until then, treat every figure as *price after recorded freight*, which is
exactly what it is.

## Other costs that are not in the data

Payment processing fees, marketplace commission, taxes, advertising, storage,
packaging, returns handling and customer service are all missing. The net
margin of 83% is not a profit margin and should never be read as one.

## Returns and refunds are not recorded

Canceled and unavailable orders are dropped (549 line items). A delivered order
that was later returned is indistinguishable from a delivered order that stayed
sold.

## One line is not one basket

Freight is recorded per item, and a line can lose money inside an order that is
fine overall. The line-level detector answers "which line costs more in freight
than it brings in", not "which order lost money".

## Scope of the sample

One Brazilian marketplace, September 2016 to October 2018, in BRL, with no
inflation adjustment. Prices may already include discounts; list prices are not
recorded. The categories are the marketplace's own, including two that are
missing from its translation file and 610 products that have no category at all.

Findings describe this dataset. They are not a claim about e-commerce in general.

## Weight is not used to explain freight

Product weight is carried in the tables and shown in the CSV, but the analysis
does not model freight from weight. Freight is whatever was recorded, and any
"why" behind it would be a guess.
