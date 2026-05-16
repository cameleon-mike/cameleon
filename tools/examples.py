from cameleon.core.registry import tool


@tool(category="math")
def add(a, b):
    """Add two numbers together."""
    return a + b


@tool(category="text")
def upper(s):
    """Convert a string to uppercase."""
    return s.upper()


@tool(category="finance")
def estimate_resale_margin(buy_price, sell_price, fees_pct=12.0):
    """Estimate resale margin after platform fees."""
    fees = sell_price * fees_pct / 100
    return {
        "gross": sell_price - buy_price,
        "net": sell_price - buy_price - fees,
        "fees": fees,
    }
