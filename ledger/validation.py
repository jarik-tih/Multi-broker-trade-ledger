from decimal import Decimal

SUPPORTED_BROKERS = {"A", "B", "C"}

SUPPORTED_SIDES = {"BUY", "SELL"}

SUPPORTED_CURRENCIES = {
    "USD",
    "EUR",
    "GBP",
    "CHF",
    "PLN",
}

VALID_ANOMALY_REASONS = {
    "duplicate",
    "bad_date",
    "missing_ticker",
    "non_positive_quantity",
    "non_positive_price",
    "unknown_currency",
    "bad_side",
    "unparseable_number",
    "sell_exceeds_holdings",
}


def is_positive(value: Decimal) -> bool:
    return value > Decimal("0")