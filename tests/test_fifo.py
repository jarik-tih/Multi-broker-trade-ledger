from datetime import datetime, timezone
from decimal import Decimal

from ledger.models import Trade
from ledger.fifo import calculate_fifo


def make_trade(
    row,
    side,
    quantity,
    price,
    fee="0",
):
    return Trade(
        broker="A",
        source_file="broker_a.csv",
        source_row=row,
        executed_at_utc=datetime(
            2026, 4, row, 12, 0, 0,
            tzinfo=timezone.utc,
        ),
        ticker="AAPL",
        side=side,
        quantity=Decimal(quantity),
        price=Decimal(price),
        fee=Decimal(fee),
        currency="USD",
        fx_rate=Decimal("1"),
        usd_price=Decimal(price),
        usd_fee=Decimal(fee),
    )


def test_fifo_calculation():
    trades = [
        make_trade(1, "BUY", "10", "100", "1"),
        make_trade(2, "BUY", "5", "120", "1"),
        make_trade(3, "SELL", "12", "150", "2"),
    ]

    pnl_rows, anomalies = calculate_fifo(trades)

    assert len(pnl_rows) == 1
    assert anomalies == []

    result = pnl_rows[0]

    # Gross P&L = 10 * 50 + 2 * 30 = 560.
    # Total fees = 1 + 1 + 2 = 4.
    assert result["realized_pnl"] == Decimal("556")

    assert result["buys"] == 2
    assert result["sells"] == 1

    assert result["quantity_bought"] == Decimal("15")
    assert result["quantity_sold"] == Decimal("12")
    assert result["open_quantity"] == Decimal("3")


def test_sell_exceeds_holdings():
    trades = [
        make_trade(1, "BUY", "5", "100"),
        make_trade(2, "SELL", "8", "120"),
    ]

    pnl_rows, anomalies = calculate_fifo(trades)

    assert len(anomalies) == 1
    assert anomalies[0].reason == "sell_exceeds_holdings"

    # Only 5 shares are matched.
    assert pnl_rows[0]["realized_pnl"] == Decimal("100")
    assert pnl_rows[0]["open_quantity"] == Decimal("0")
