from datetime import timedelta, date
from decimal import Decimal
from bisect import bisect_right

import requests

from ledger.models import Trade


API_URL = "https://api.frankfurter.dev/v1"


def fetch_currency_rates(
    currency: str,
    start_date: date,
    end_date: date,
) -> dict[date, Decimal]:
    """
    Fetch historical currency rates against USD.

    One request retrieves the entire date range.
    """

    url = (
        f"{API_URL}/"
        f"{start_date.isoformat()}..{end_date.isoformat()}"
    )

    response = requests.get(
        url,
        params={
            "base": currency,
            "symbols": "USD",
        },
        timeout=20,
    )

    response.raise_for_status()

    payload = response.json()

    rates = {}

    for date_string, values in payload.get("rates", {}).items():
        if "USD" not in values:
            continue

        rates[date.fromisoformat(date_string)] = Decimal(
            str(values["USD"])
        )

    if not rates:
        raise RuntimeError(
            f"No FX rates returned for {currency}"
        )

    return rates


def get_previous_rate(
    rates: dict[date, Decimal],
    trade_date: date,
):
    """
    Return the latest available rate on or before trade_date.
    """

    available_dates = sorted(rates.keys())

    index = bisect_right(
        available_dates,
        trade_date,
    ) - 1

    if index < 0:
        raise RuntimeError(
            f"No previous FX rate available for {trade_date}"
        )

    fx_date = available_dates[index]

    return rates[fx_date], fx_date


def convert_trades_to_usd(
    trades: list[Trade],
) -> list[Trade]:
    """
    Convert all trades into USD.

    USD trades use rate 1.
    Other currencies are fetched in batches.

    Maximum HTTP requests per run: 10.
    """

    if not trades:
        return trades

    currencies = {
        trade.currency
        for trade in trades
        if trade.currency != "USD"
    }

    if len(currencies) > 10:
        raise RuntimeError(
            "FX request limit exceeded: more than 10 currencies"
        )

    earliest_date = min(
        trade.executed_at_utc.date()
        for trade in trades
    )

    latest_date = max(
        trade.executed_at_utc.date()
        for trade in trades
    )

    # Include earlier dates for weekends and ECB holidays.
    start_date = earliest_date - timedelta(days=14)

    # One API request per non-USD currency.
    rates_by_currency = {}

    for currency in sorted(currencies):
        rates_by_currency[currency] = fetch_currency_rates(
            currency=currency,
            start_date=start_date,
            end_date=latest_date,
        )

    for trade in trades:
        trade_date = trade.executed_at_utc.date()

        if trade.currency == "USD":
            fx_rate = Decimal("1")
            fx_date = trade_date

        else:
            fx_rate, fx_date = get_previous_rate(
                rates_by_currency[trade.currency],
                trade_date,
            )

        trade.fx_rate = fx_rate
        trade.fx_date = fx_date

        trade.usd_price = trade.price * fx_rate
        trade.usd_fee = trade.fee * fx_rate

    return trades
