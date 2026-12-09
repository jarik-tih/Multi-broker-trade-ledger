import argparse
import sys
from pathlib import Path

import requests

from ledger.parsers import parse_all
from ledger.validation import validate_trades
from ledger.deduplication import deduplicate_trades
from ledger.fx import convert_trades_to_usd
from ledger.fifo import calculate_fifo
from ledger.export import (
    export_ledger,
    export_pnl,
    export_anomalies,
)


def main():
    parser = argparse.ArgumentParser(
        description="Multi-broker trade ledger"
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data"),
        help="Directory containing broker input files",
    )

    parser.add_argument(
        "--out",
        type=Path,
        default=Path("output"),
        help="Directory for generated CSV files",
    )

    args = parser.parse_args()

    try:
        # 1. Parse source files.
        trades, parsing_anomalies = parse_all(args.input)

        # 2. Validate parsed trades.
        valid_trades, validation_anomalies = validate_trades(trades)

        # 3. Remove duplicates.
        unique_trades, duplicate_anomalies = (
            deduplicate_trades(valid_trades)
        )

        # 4. Sort all brokers' trades together.
        unique_trades.sort(
            key=lambda trade: (
                trade.executed_at_utc,
                trade.trade_id,
            )
        )

        # 5. Convert prices and fees into USD.
        convert_trades_to_usd(unique_trades)

        # 6. Calculate FIFO P&L.
        pnl_rows, fifo_anomalies = calculate_fifo(
            unique_trades
        )

        # 7. Combine all anomalies.
        all_anomalies = (
            parsing_anomalies
            + validation_anomalies
            + duplicate_anomalies
            + fifo_anomalies
        )

        # 8. Export results.
        export_ledger(unique_trades, args.out)
        export_pnl(pnl_rows, args.out)
        export_anomalies(all_anomalies, args.out)

        # 9. Print execution summary.
        print("Trade ledger successfully generated.")
        print(f"Parsed trades: {len(trades)}")
        print(f"Valid unique trades: {len(unique_trades)}")
        print(f"Tickers: {len(pnl_rows)}")
        print(f"Anomalies: {len(all_anomalies)}")
        print(f"Output directory: {args.out.resolve()}")

        return 0

    except (
        requests.RequestException,
        RuntimeError,
        FileNotFoundError,
        ValueError,

    ) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
