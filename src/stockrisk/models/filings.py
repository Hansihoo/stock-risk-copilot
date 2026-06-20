from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class FilingItem:
    ticker: str
    company_name: str
    cik: str
    accession_number: str
    form_type: str
    filing_date: str
    report_date: str
    primary_document: str
    description: str
    source: str = "SEC EDGAR"


@dataclass(frozen=True)
class FilingSnapshot:
    as_of: str
    source: str
    filings: Tuple[FilingItem, ...]
    missing_data: Tuple[str, ...] = ()
    fallback: bool = False
