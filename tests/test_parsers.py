
from datetime import timezone
from decimal import Decimal

import pytest

from ledger.parsers import (
    normalize_ticker,
    normalize_side,
    parse_decimal,
    parse_c_date,
    ParseError,
)


def test_normalize_ticker():
    assert normalize_ticker("ASML.NL") == "ASML"
    assert normalize_ticker(" sap.de ") == "SAP"
    assert normalize_ticker("AAPL.US") == "AAPL"
    assert normalize_ticker("MSFT") == "MSFT"
    assert normalize_ticker("") == ""


def test_normalize_side():
    assert normalize_side("Buy") == "BUY"
    assert normalize_side("B") == "BUY"
    assert normalize_side("sell") == "SELL"
    assert normalize_side("S") == "SELL"


def test_parse_european_decimal():
    assert parse_decimal(
        "1 179,46",
        european_format=True,
    ) == Decimal("1179.46")


def test_parse_decimal():
    assert parse_decimal("12.50") == Decimal("12.50")


def test_parse_invalid_decimal():
    with pytest.raises(ParseError):
        parse_decimal("1O")


def test_parse_c_date_converts_to_utc():
    result = parse_c_date("2026-04-13T12:49:02+02:00")

    assert result.hour == 10
    assert result.minute == 49
    assert result.second == 2
    assert result.tzinfo == timezone.utc


def test_parse_c_date_with_z():
    result = parse_c_date("2026-04-13T12:49:02Z")

    assert result.hour == 12
    assert result.tzinfo == timezone.utc
