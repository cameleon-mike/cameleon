from cameleon.core.registry import tool

EBAY_FEE_PCT = 0.13
COST_CEILING_PCT = 0.75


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


@tool(category="flip")
def score_espresso_deal(brand, model, asking_price, condition, est_resale, shipping_cost=25):
    """Score a second-hand espresso machine deal: BUY or SKIP using the 75% cost-ceiling rule."""
    frais_ebay = est_resale * EBAY_FEE_PCT
    cout_total = asking_price + shipping_cost + frais_ebay
    seuil = est_resale * COST_CEILING_PCT
    verdict = "BUY" if cout_total <= seuil else "SKIP"
    net_return_eur = est_resale - cout_total
    roi_pct = net_return_eur / cout_total * 100
    return {
        "verdict": verdict,
        "brand": brand,
        "model": model,
        "asking_price": asking_price,
        "est_resale": est_resale,
        "cout_total": cout_total,
        "seuil": seuil,
        "net_return_eur": net_return_eur,
        "roi_pct": roi_pct,
    }
