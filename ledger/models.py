from dataclasses import dataclass
from datetime import datetime, date
from decimal import Decimal
from typing import Optional


@dataclass
class Trade:
    """
    Unified representation of a trade from any broker.
    """

    broker: str
    source_file: str
    source_row: int

    executed_at_utc: datetime
    ticker: str
    side: str

    quantity: Decimal
    price: Decimal
    fee: Decimal
    currency: str

    # FX information. Filled during the FX conversion stage.
    fx_rate: Optional[Decimal] = None
    fx_date: Optional[date] = None

    # USD values. Filled during the FX conversion stage.
    usd_price: Optional[Decimal] = None
    usd_fee: Optional[Decimal] = None

    @property
    def trade_id(self) -> str:
        """
        Unique identifier based on broker and source row.
        """
        return f"{self.broker}-{self.source_row}"


@dataclass
class Anomaly:
    """
    A rejected trade or a trade-related warning.
    """

    broker: str
    source_file: str
    source_row: int
    reason: str
    details: str = ""