
# Notes

## Assumptions
- Broker A does not provide currency, so USD is assumed.
- Broker A dates use MM/DD/YYYY.
- Broker B dates use DD.MM.YYYY.
- Broker B numbers use European decimal formatting.
- Broker C creates one trade per fill.
- Broker C source_row is sequential across all fills.
- All timestamps are normalized to UTC.
- Ticker suffixes are removed.
- Unsupported currencies are rejected.
- Duplicate detection uses a one-second tolerance.
- FIFO is calculated globally per ticker across brokers.
- USD is the reporting currency.
- Missing FX dates use the latest earlier ECB rate.
- All fees for a ticker are deducted from its realized P&L.

## Limitations
- FX rates require access to the Frankfurter API.
- FX data is loaded once per non-USD currency per run.
- Maximum FX requests per run: 10.

## Next steps
- Add more parser edge-case tests.
- Add mocked FX API tests.
- Improve logging and error reporting.
- Add integration tests for all three input files.

## Time spent
- Implementation: almost 3 hours
- Testing: while developing code I tested functions  
- Documentation: last 10 minutes
