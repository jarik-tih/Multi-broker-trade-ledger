from collections import defaultdict, deque
from decimal import Decimal

from ledger.models import Trade, Anomaly

ZERO = Decimal("0")

def calculate_fifo(trades: list[Trade]):
    """
    Calculate FIFO realized P&L per ticker.

    Trades from all brokers are processed together.

    Returns:
        pnl_rows: aggregated P&L per ticker
        anomalies: sell_exceeds_holdings warnings
    """

    # Deterministic order across all brokers.
    ordered_trades = sorted(
        trades,
        key=lambda trade: (
            trade.executed_at_utc,
            trade.trade_id,
        ),
    )

    # One FIFO queue per ticker.
    open_lots = defaultdict(deque)

    stats = defaultdict(
        lambda: {
            "buys": 0,
            "sells": 0,
            "quantity_bought": ZERO,
            "quantity_sold": ZERO,
            "matched_sold": ZERO,
            "gross_realized_pnl": ZERO,
            "total_fees": ZERO,
        }
    )

    anomalies = []

    for trade in ordered_trades:
        ticker = trade.ticker
        current = stats[ticker]

        if trade.usd_price is None or trade.usd_fee is None:
            raise ValueError(
                f"Trade {trade.trade_id} has no USD conversion"
            )

        current["total_fees"] += trade.usd_fee

        if trade.side == "BUY":
            current["buys"] += 1
            current["quantity_bought"] += trade.quantity

            open_lots[ticker].append(
                {
                    "quantity": trade.quantity,
                    "price": trade.usd_price,
                }
            )

        elif trade.side == "SELL":
            current["sells"] += 1
            current["quantity_sold"] += trade.quantity

            remaining_to_sell = trade.quantity

            while (
                remaining_to_sell > ZERO
                and open_lots[ticker]
            ):
                lot = open_lots[ticker][0]

                matched_quantity = min(
                    remaining_to_sell,
                    lot["quantity"],
                )

                profit = matched_quantity * (
                    trade.usd_price - lot["price"]
                )

                current["gross_realized_pnl"] += profit
                current["matched_sold"] += matched_quantity

                lot["quantity"] -= matched_quantity
                remaining_to_sell -= matched_quantity

                if lot["quantity"] == ZERO:
                    open_lots[ticker].popleft()

            if remaining_to_sell > ZERO:
                anomalies.append(
                    Anomaly(
                        broker=trade.broker,
                        source_file=trade.source_file,
                        source_row=trade.source_row,
                        reason="sell_exceeds_holdings",
                        details=(
                            f"Unmatched sell quantity: "
                            f"{remaining_to_sell}"
                        ),
                    )
                )

    pnl_rows = []

    for ticker, current in sorted(stats.items()):
        open_quantity = (
            current["quantity_bought"]
            - current["matched_sold"]
        )

        realized_pnl = (
            current["gross_realized_pnl"]
            - current["total_fees"]
        )

        pnl_rows.append(
            {
                "ticker": ticker,
                "buys": current["buys"],
                "sells": current["sells"],
                "quantity_bought": current["quantity_bought"],
                "quantity_sold": current["quantity_sold"],
                "open_quantity": open_quantity,
                "realized_pnl": realized_pnl,
            }
        )

    return pnl_rows, anomalies
