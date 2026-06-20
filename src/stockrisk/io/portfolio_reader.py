from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, Set, Tuple

from stockrisk.models.portfolio import Portfolio, PortfolioHolding

BASE_COLUMNS = {"ticker", "name", "market", "sector", "theme", "currency"}
WEIGHT_COLUMNS = BASE_COLUMNS | {"weight"}
ITEMIZED_COLUMNS = BASE_COLUMNS | {"quantity", "average_price"}
CURRENT_PRICE_COLUMNS = {"current_price", "return_pct"}


class PortfolioValidationError(ValueError):
    pass


def read_portfolio(path: Path) -> Portfolio:
    if not path.exists():
        raise PortfolioValidationError("portfolio_missing: data/portfolio.csv 파일이 없습니다.")

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise PortfolioValidationError("portfolio_invalid: CSV 헤더가 없습니다.")

        normalized_fieldnames = {field.strip().lower() for field in reader.fieldnames}
        mode = _detect_mode(normalized_fieldnames)
        missing = _missing_required_columns(normalized_fieldnames)
        if missing:
            raise PortfolioValidationError(
                "portfolio_invalid: 필수 컬럼이 없습니다: %s" % ", ".join(sorted(missing))
            )

        pending_holdings: List[PortfolioHolding] = []
        seen_tickers: Set[str] = set()
        for row_number, row in enumerate(reader, start=2):
            normalized = _normalize_row(row)
            holding = _holding_from_row(normalized, row_number, mode)
            if holding.ticker in seen_tickers:
                raise PortfolioValidationError(
                    "portfolio_invalid: 중복 티커가 있습니다: %s" % holding.ticker
                )
            seen_tickers.add(holding.ticker)
            pending_holdings.append(holding)

    holdings = (
        _calculate_itemized_weights(pending_holdings)
        if mode == "itemized"
        else tuple(pending_holdings)
    )

    if not holdings:
        raise PortfolioValidationError("portfolio_invalid: 보유 종목이 없습니다.")

    total_weight = sum(holding.weight for holding in holdings)
    if total_weight <= 0:
        raise PortfolioValidationError("portfolio_invalid: 비중 합계가 0보다 커야 합니다.")
    if total_weight > 100.5:
        raise PortfolioValidationError(
            "portfolio_invalid: 비중 합계가 100%%를 초과했습니다: %.2f%%" % total_weight
        )

    warnings: List[str] = []
    if total_weight < 99.5:
        warnings.append(
            "비중 합계가 %.2f%%입니다. 현금 또는 누락 종목이 있는지 확인하세요." % total_weight
        )

    return Portfolio(holdings=tuple(holdings), warnings=tuple(warnings))


def _normalize_row(row: Dict[str, str]) -> Dict[str, str]:
    return {
        key.strip().lower(): (value or "").strip() for key, value in row.items() if key is not None
    }


def _detect_mode(fieldnames: Set[str]) -> str:
    if fieldnames >= WEIGHT_COLUMNS:
        return "weight"
    if fieldnames >= ITEMIZED_COLUMNS and fieldnames & CURRENT_PRICE_COLUMNS:
        return "itemized"
    return "invalid"


def _missing_required_columns(fieldnames: Set[str]) -> Set[str]:
    if _detect_mode(fieldnames) != "invalid":
        return set()
    weight_missing = WEIGHT_COLUMNS - fieldnames
    itemized_missing = ITEMIZED_COLUMNS - fieldnames
    if not fieldnames & CURRENT_PRICE_COLUMNS:
        itemized_missing = itemized_missing | {"current_price 또는 return_pct"}
    return weight_missing if len(weight_missing) <= len(itemized_missing) else itemized_missing


def _holding_from_row(row: Dict[str, str], row_number: int, mode: str) -> PortfolioHolding:
    required_columns = WEIGHT_COLUMNS if mode == "weight" else ITEMIZED_COLUMNS
    values = {column: row.get(column, "") for column in required_columns}
    empty_columns = [column for column, value in values.items() if value == ""]
    if empty_columns:
        raise PortfolioValidationError(
            "portfolio_invalid: %s행에 빈 값이 있습니다: %s"
            % (row_number, ", ".join(sorted(empty_columns)))
        )

    ticker = values["ticker"].upper()
    quantity = 0.0
    average_price = 0.0
    current_price = 0.0
    cost_basis = 0.0
    current_value = 0.0
    return_pct = 0.0
    valuation_currency = values["currency"].upper()
    if mode == "itemized":
        quantity = _parse_positive_float(row.get("quantity", "0"), row_number, "quantity")
        average_price = _parse_non_negative_float(
            row.get("average_price", "0"), row_number, "average_price"
        )
        current_price = _parse_current_price(row, average_price, row_number)
        fx_rate = _parse_fx_rate(row, values["currency"], row_number)
        if fx_rate != 1 or values["currency"].upper() == "KRW":
            valuation_currency = "KRW"
        cost_basis = round(quantity * average_price * fx_rate, 4)
        current_value = round(quantity * current_price * fx_rate, 4)
        return_pct = _calculate_return_pct(average_price, current_price)
    weight = _parse_weight(row.get("weight", ""), row_number) if mode == "weight" else 0.0
    return PortfolioHolding(
        ticker=ticker,
        name=values["name"],
        market=values["market"].upper(),
        sector=values["sector"],
        theme=values["theme"],
        weight=weight,
        currency=values["currency"].upper(),
        quantity=quantity,
        average_price=average_price,
        current_price=current_price,
        cost_basis=cost_basis,
        current_value=current_value,
        valuation_currency=valuation_currency,
        unrealized_return_pct=return_pct,
        price_source=row.get("price_source", ""),
        liquidity=row.get("liquidity", ""),
    )


def _parse_weight(raw_value: str, row_number: int) -> float:
    try:
        weight = float(raw_value)
    except ValueError as exc:
        raise PortfolioValidationError(
            "portfolio_invalid: %s행 weight가 숫자가 아닙니다: %s" % (row_number, raw_value)
        ) from exc

    if weight <= 0:
        raise PortfolioValidationError(
            "portfolio_invalid: %s행 weight는 0보다 커야 합니다." % row_number
        )
    if weight <= 1:
        weight *= 100
    return round(weight, 4)


def _parse_positive_float(raw_value: str, row_number: int, column: str) -> float:
    value = _parse_non_negative_float(raw_value, row_number, column)
    if value <= 0:
        raise PortfolioValidationError(
            "portfolio_invalid: %s행 %s는 0보다 커야 합니다." % (row_number, column)
        )
    return value


def _parse_non_negative_float(raw_value: str, row_number: int, column: str) -> float:
    if raw_value == "":
        return 0.0
    try:
        value = float(raw_value)
    except ValueError as exc:
        raise PortfolioValidationError(
            "portfolio_invalid: %s행 %s가 숫자가 아닙니다: %s" % (row_number, column, raw_value)
        ) from exc
    if value < 0:
        raise PortfolioValidationError(
            "portfolio_invalid: %s행 %s는 0 이상이어야 합니다." % (row_number, column)
        )
    return round(value, 4)


def _parse_current_price(row: Dict[str, str], average_price: float, row_number: int) -> float:
    current_raw = row.get("current_price", "")
    if current_raw:
        return _parse_non_negative_float(current_raw, row_number, "current_price")
    return_raw = row.get("return_pct", "")
    if return_raw:
        return_pct = _parse_signed_float(return_raw, row_number, "return_pct")
        return round(average_price * (1 + return_pct / 100), 4)
    raise PortfolioValidationError(
        "portfolio_invalid: %s행에 current_price 또는 return_pct가 필요합니다." % row_number
    )


def _parse_signed_float(raw_value: str, row_number: int, column: str) -> float:
    try:
        return round(float(raw_value), 4)
    except ValueError as exc:
        raise PortfolioValidationError(
            "portfolio_invalid: %s행 %s가 숫자가 아닙니다: %s" % (row_number, column, raw_value)
        ) from exc


def _calculate_return_pct(average_price: float, current_price: float) -> float:
    if average_price <= 0:
        return 0.0
    return round(((current_price - average_price) / average_price) * 100, 4)


def _calculate_itemized_weights(
    holdings: List[PortfolioHolding],
) -> Tuple[PortfolioHolding, ...]:
    total_value = sum(holding.current_value for holding in holdings)
    if total_value <= 0:
        raise PortfolioValidationError("portfolio_invalid: 평가금액 합계가 0보다 커야 합니다.")
    return tuple(
        PortfolioHolding(
            ticker=holding.ticker,
            name=holding.name,
            market=holding.market,
            sector=holding.sector,
            theme=holding.theme,
            weight=round((holding.current_value / total_value) * 100, 3),
            currency=holding.currency,
            quantity=holding.quantity,
            average_price=holding.average_price,
            current_price=holding.current_price,
            cost_basis=holding.cost_basis,
            current_value=holding.current_value,
            valuation_currency=holding.valuation_currency,
            unrealized_return_pct=holding.unrealized_return_pct,
            price_source=holding.price_source,
            liquidity=holding.liquidity,
        )
        for holding in holdings
    )


def _parse_fx_rate(row: Dict[str, str], currency: str, row_number: int) -> float:
    raw_value = row.get("fx_rate_krw", "")
    if raw_value:
        return _parse_positive_float(raw_value, row_number, "fx_rate_krw")
    if currency.upper() == "KRW":
        return 1.0
    return 1.0
