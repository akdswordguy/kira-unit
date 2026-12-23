def order_total(prices, discount=0):
    if not prices:
        return 0
    total = sum(prices)
    if discount < 0 or discount > 100:
        raise ValueError("discount must be 0-100")
    return round(total * (1 - discount / 100), 2)