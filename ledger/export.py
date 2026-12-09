import csv
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from ledger.models import Trade, Anomaly


def format_decimal(
    value: Decimal,
    places: int | None = None,
) -> str:
    """
    Format Decimal for CSV output.

    Rounding is performed only during export.
    """

    if places is None:
        return format(value, "f")

    quantum = Decimal("1").scaleb(-places)

    return format(
        value.quantize(
            quantum,
            rounding=ROUND_HALF_UP,
        ),
        "f",
    )


def export_ledger(
    trades: list[Trade],
    output_dir: Path,
):
    output_dir.mkdir(parents=True, exist_ok=True)

    path = output_dir / "ledger.csv"

    fieldnames = [
        "trade_id",
        "broker",
        "executed_at_utc",
        "ticker",
        "side",
        "quantity",
        "price",
        "fee",
        "currency",
        "usd_price",
        "usd_fee",
        "fx_rate",
        "fx_date",
        "source_file",
        "source_row",
    ]

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()

        for trade in trades:
            if (
                trade.usd_price is None
                or trade.usd_fee is None
                or trade.fx_rate is None
                or trade.fx_date is None
            ):
                raise ValueError(
                    f"Trade {trade.trade_id} has incomplete FX data"
                )

            writer.writerow(
                {
                    "trade_id": trade.trade_id,
                    "broker": trade.broker,
                    "executed_at_utc": (
                        trade.executed_at_utc.strftime(
                            "%Y-%m-%dT%H:%M:%SZ"
                        )
                    ),
                    "ticker": trade.ticker,
                    "side": trade.side,
                    "quantity": format_decimal(trade.quantity),
                    "price": format_decimal(trade.price),
                    "fee": format_decimal(trade.fee),
                    "currency": trade.currency,
                    "usd_price": format_decimal(
                        trade.usd_price,
                        4,
                    ),
                    "usd_fee": format_decimal(
                        trade.usd_fee,
                        4,
                    ),
                    "fx_rate": format_decimal(
                        trade.fx_rate,
                        6,
                    ),
                    "fx_date": trade.fx_date.isoformat(),
                    "source_file": trade.source_file,
                    "source_row": trade.source_row,
                }
            )


def export_pnl(
    pnl_rows: list[dict],
    output_dir: Path,
):
    output_dir.mkdir(parents=True, exist_ok=True)

    path = output_dir / "pnl.csv"

    fieldnames = [
        "ticker",
        "buys",
        "sells",
        "quantity_bought",
        "quantity_sold",
        "open_quantity",
        "realized_pnl",
    ]

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()

        for row in pnl_rows:
            writer.writerow(
                {
                    "ticker": row["ticker"],
                    "buys": row["buys"],
                    "sells": row["sells"],
                    "quantity_bought": format_decimal(
                        row["quantity_bought"]
                    ),
                    "quantity_sold": format_decimal(
                        row["quantity_sold"]
                    ),
                    "open_quantity": format_decimal(
                        row["open_quantity"]
                    ),
                    "realized_pnl": format_decimal(
                        row["realized_pnl"],
                        2,
                    ),
                }
            )


def export_anomalies(
    anomalies: list[Anomaly],
    output_dir: Path,
):
    output_dir.mkdir(parents=True, exist_ok=True)

    path = output_dir / "anomalies.csv"

    fieldnames = [
        "broker",
        "source_file",
        "source_row",
        "reason",
        "details",
    ]

    with path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()

        for anomaly in anomalies:
            writer.writerow(
                {
                    "broker": anomaly.broker,
                    "source_file": anomaly.source_file,
                    "source_row": anomaly.source_row,
                    "reason": anomaly.reason,
                    "details": anomaly.details,
                }
            )
