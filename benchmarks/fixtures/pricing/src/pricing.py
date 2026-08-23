def final_price(subtotal: float, shipping: float) -> float:
    """Apply a 10% discount to qualifying orders, then add shipping."""
    if subtotal > 100:
        subtotal *= 0.9
    return round(subtotal + shipping, 2)
