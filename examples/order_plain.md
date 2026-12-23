# order_total

`order_total` works out how much a customer pays for an order.

It takes a list of item prices and adds them up. If the list is empty, the
order costs nothing, so it returns 0.

You can also give it a discount. The discount is a percentage between 0 and 100,
so 10 means ten percent off, and it is taken off the total. A discount below 0 or
above 100 makes no sense, and the function raises a ValueError for it.

The amount it returns is money, so it is always rounded to 2 decimal places.
