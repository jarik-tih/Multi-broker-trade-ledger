from pathlib import Path

from ledger.parsers import parse_all
input_dir = Path("data")

trades, anomalies = parse_all(input_dir)

print("Parsed trades:", len(trades))
print("Parsing anomalies:", len(anomalies))

print("\nFirst 5 trades:")

for trade in trades[:5]:
    print(
        trade.trade_id,
        trade.ticker,
        trade.side,
        trade.quantity,
        trade.price,
        trade.currency,
        trade.executed_at_utc,
    )

print("\nParsing anomalies:")

for anomaly in anomalies:
    print(
        anomaly.broker,
        anomaly.source_row,
        anomaly.reason,
        anomaly.details,
    )
