from decimal import Decimal
from ledger.models import Trade, Anomaly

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

def validate_trades(trades: list[Trade]):
    """
    Validate parsed trades.

    Each invalid trade receives exactly one anomaly reason.
    Invalid trades are excluded from the result.
    """

    valid_trades = []
    anomalies = []

    for trade in trades:
        reason = None
        details = ""

        if not trade.ticker:
            reason = "missing_ticker"
            details = "Ticker is empty"

        elif trade.side not in SUPPORTED_SIDES:
            reason = "bad_side"
            details = f"Unsupported side: {trade.side}"

        elif trade.currency not in SUPPORTED_CURRENCIES:
            reason = "unknown_currency"
            details = f"Unsupported currency: {trade.currency}"

        elif not is_positive(trade.quantity):
            reason = "non_positive_quantity"
            details = f"Invalid quantity: {trade.quantity}"

        elif not is_positive(trade.price):
            reason = "non_positive_price"
            details = f"Invalid price: {trade.price}"

        if reason is not None:
            anomalies.append(
                Anomaly(
                    broker=trade.broker,
                    source_file=trade.source_file,
                    source_row=trade.source_row,
                    reason=reason,
                    details=details,
                )
            )
        else:
            valid_trades.append(trade)

    return valid_trades, anomalies
