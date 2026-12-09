import csv
import json

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Optional

from ledger.models import Trade, Anomaly


class ParseError(Exception):
    def __init__(self, reason: str, details: str):
        super().__init__(details)
        self.reason = reason
        self.details = details


def normalize_ticker(value: Optional[str]) -> str:
    if value is None:
        return ""

    ticker = value.strip().upper()

    # Remove exchange suffix: SAP.DE -> SAP
    if "." in ticker:
        ticker = ticker.split(".", 1)[0]

    return ticker


def normalize_side(value: Optional[str]) -> str:
    if value is None:
        return ""

    side = value.strip().upper()

    mapping = {
        "BUY": "BUY",
        "B": "BUY",
        "SELL": "SELL",
        "S": "SELL",
    }

    return mapping.get(side, side)


def parse_decimal(value, european_format=False) -> Decimal:
    """
    Convert a source value into Decimal.

    European format example:
        '1 179,46' -> Decimal('1179.46')
    """

    if value is None:
        raise ParseError(
            "unparseable_number",
            "Numeric value is missing",
        )

    text = str(value).strip()

    if not text:
        raise ParseError(
            "unparseable_number",
            "Numeric value is empty",
        )

    if european_format:
        text = text.replace(" ", "")
        text = text.replace("\u00a0", "")
        text = text.replace(",", ".")

    try:
        number = Decimal(text)
        if not number.is_finite():
            raise ParseError(
                "unparseable_number",
                f"Non-finite number: {value!r}",
            )
        return number
    except InvalidOperation:
        raise ParseError(
            "unparseable_number",
            f"Cannot parse number: {value!r}",
        )


def parse_a_date(value: str) -> datetime:
    try:
        parsed = datetime.strptime(value.strip(), "%m/%d/%Y")
        return parsed.replace(tzinfo=timezone.utc)
    except (ValueError, AttributeError):
        raise ParseError(
            "bad_date",
            f"Invalid Broker A date: {value!r}",
        )


def parse_b_date(value: str) -> datetime:
    try:
        parsed = datetime.strptime(value.strip(), "%d.%m.%Y")
        return parsed.replace(tzinfo=timezone.utc)
    except (ValueError, AttributeError):
        raise ParseError(
            "bad_date",
            f"Invalid Broker B date: {value!r}",
        )


def parse_c_date(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(
            value.strip().replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed.astimezone(timezone.utc)

    except (ValueError, AttributeError):
        raise ParseError(
            "bad_date",
            f"Invalid Broker C timestamp: {value!r}",
        )


def make_trade(
    broker: str,
    source_file: str,
    source_row: int,
    executed_at_utc: datetime,
    ticker: str,
    side: str,
    quantity: Decimal,
    price: Decimal,
    fee: Decimal,
    currency: str,
) -> Trade:

    return Trade(
        broker=broker,
        source_file=source_file,
        source_row=source_row,
        executed_at_utc=executed_at_utc,
        ticker=normalize_ticker(ticker),
        side=normalize_side(side),
        quantity=quantity,
        price=price,
        fee=fee,
        currency=currency.strip().upper(),
    )


def parse_broker_a(path: Path):
    """
    Broker A:
    Date,Symbol,Side,Quantity,Price,Commission

    Date format: MM/DD/YYYY
    Currency: USD (not provided by the source).
    """

    trades = []
    anomalies = []

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:
            source_row = reader.line_num

            # Empty physical lines are not trades.
            if not row or not any(
                value and value.strip()
                for value in row.values()
            ):
                continue

            try:
                trade = make_trade(
                    broker="A",
                    source_file=path.name,
                    source_row=source_row,
                    executed_at_utc=parse_a_date(row.get("Date")),
                    ticker=row.get("Symbol"),
                    side=row.get("Side"),
                    quantity=parse_decimal(row.get("Quantity")),
                    price=parse_decimal(row.get("Price")),
                    fee=parse_decimal(row.get("Commission")),
                    currency="USD",
                )

                trades.append(trade)

            except ParseError as error:
                anomalies.append(
                    Anomaly(
                        broker="A",
                        source_file=path.name,
                        source_row=source_row,
                        reason=error.reason,
                        details=error.details,
                    )
                )

    return trades, anomalies


def parse_broker_b(path: Path):
    """
    Broker B:
    Trade Date;Instrument;Direction;Quantity;Price;Currency;Fee

    Date format: DD.MM.YYYY
    Decimal format: 1 179,46
    """

    trades = []
    anomalies = []

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        reader = csv.DictReader(file, delimiter=";")

        for row in reader:
            source_row = reader.line_num

            if not row or not any(
                value and value.strip()
                for value in row.values()
            ):
                continue

            try:
                trade = make_trade(
                    broker="B",
                    source_file=path.name,
                    source_row=source_row,
                    executed_at_utc=parse_b_date(
                        row.get("Trade Date")
                    ),
                    ticker=row.get("Instrument"),
                    side=row.get("Direction"),
                    quantity=parse_decimal(
                        row.get("Quantity"),
                        european_format=True,
                    ),
                    price=parse_decimal(
                        row.get("Price"),
                        european_format=True,
                    ),
                    fee=parse_decimal(
                        row.get("Fee"),
                        european_format=True,
                    ),
                    currency=row.get("Currency", ""),
                )

                trades.append(trade)

            except ParseError as error:
                anomalies.append(
                    Anomaly(
                        broker="B",
                        source_file=path.name,
                        source_row=source_row,
                        reason=error.reason,
                        details=error.details,
                    )
                )

    return trades, anomalies


def parse_broker_c(path: Path):
    """
    Broker C:
    JSON document containing orders and nested fills.

    One fill = one trade.
    source_row = sequential fill number across all orders.
    """

    trades = []
    anomalies = []

    try:
        with path.open("r", encoding="utf-8") as file:
            document = json.load(file)

    except (json.JSONDecodeError, OSError) as error:
        raise RuntimeError(
            f"Cannot read Broker C JSON: {error}"
        )

    source_row = 0

    for order in document.get("orders", []):
        ticker = order.get("symbol", "")
        side = order.get("side", "")
        currency = order.get("currency", "")

        for fill in order.get("fills", []):
            source_row += 1

            try:
                trade = make_trade(
                    broker="C",
                    source_file=path.name,
                    source_row=source_row,
                    executed_at_utc=parse_c_date(
                        fill.get("executed_at")
                    ),
                    ticker=ticker,
                    side=side,
                    quantity=parse_decimal(
                        fill.get("quantity")
                    ),
                    price=parse_decimal(
                        fill.get("price")
                    ),
                    fee=parse_decimal(
                        fill.get("fee")
                    ),
                    currency=currency,
                )

                trades.append(trade)

            except ParseError as error:
                anomalies.append(
                    Anomaly(
                        broker="C",
                        source_file=path.name,
                        source_row=source_row,
                        reason=error.reason,
                        details=error.details,
                    )
                )

    return trades, anomalies


def parse_all(input_dir: Path):
    """
    Parse all three broker files.

    Returns:
        trades: list[Trade]
        anomalies: list[Anomaly]
    """

    parsers = [
        ("broker_a.csv", parse_broker_a),
        ("broker_b.csv", parse_broker_b),
        ("broker_c.json", parse_broker_c),
    ]

    all_trades = []
    all_anomalies = []

    for filename, parser in parsers:
        path = input_dir / filename

        if not path.exists():
            raise FileNotFoundError(
                f"Required input file not found: {path}"
            )

        trades, anomalies = parser(path)

        all_trades.extend(trades)
        all_anomalies.extend(anomalies)

    return all_trades, all_anomalies
