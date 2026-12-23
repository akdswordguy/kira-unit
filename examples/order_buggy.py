# Same as order.py, with REQ-005 deliberately broken: the rounding is gone.
# Used to check that the agent catches a real defect instead of blessing it.
def order_total(prices, discount=0):
    if not prices:
        return 0
    total = sum(prices)
    if discount < 0 or discount > 100:
        raise ValueError("discount must be 0-100")
    return total * (1 - discount / 100)
