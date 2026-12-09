from datetime import timedelta

from ledger.models import Trade, Anomaly


def deduplicate_trades(trades: list[Trade]):
    """
    Remove duplicate trades.

    The first valid trade is kept.
    Every later duplicate is added to anomalies.
    """

    kept_trades = []
    anomalies = []

    # For each matching trade key, remember kept timestamps.
    seen = {}

    for trade in trades:
        key = (
            trade.broker,
            trade.ticker,
            trade.side,
            trade.quantity,
            trade.price,
        )

        previous_timestamps = seen.get(key, [])

        is_duplicate = any(
            abs(
                trade.executed_at_utc - previous_timestamp
            ) <= timedelta(seconds=1)
            for previous_timestamp in previous_timestamps
        )

        if is_duplicate:
            anomalies.append(
                Anomaly(
                    broker=trade.broker,
                    source_file=trade.source_file,
                    source_row=trade.source_row,
                    reason="duplicate",
                    details="Trade matches an earlier kept trade",
                )
            )
            continue

        kept_trades.append(trade)

        seen.setdefault(key, []).append(
            trade.executed_at_utc
        )

    return kept_trades, anomalies