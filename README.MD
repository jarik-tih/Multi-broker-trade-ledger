
# Multi-Broker Trade Ledger

Python 3.11+ CLI for normalizing trades from three brokers.
- Parses CSV and JSON broker exports.
- Validates and deduplicates trades.
- Converts prices and fees to USD using Frankfurter API.
- Calculates realized P&L using FIFO across all brokers.
- Exports ledger.csv, pnl.csv and anomalies.csv.

Run: `python -m ledger --input data/ --out output/`
Tests: `pytest -v`
