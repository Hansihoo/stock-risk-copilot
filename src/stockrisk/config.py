from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProjectPaths:
    root: Path

    @classmethod
    def from_root(cls, root: Path) -> "ProjectPaths":
        return cls(root=root.resolve())

    @property
    def data_dir(self) -> Path:
        return self.root / "data"

    @property
    def fixtures_dir(self) -> Path:
        return self.data_dir / "fixtures"

    @property
    def reports_dir(self) -> Path:
        return self.root / "reports"

    @property
    def logs_dir(self) -> Path:
        return self.root / "logs"

    @property
    def raw_cache_dir(self) -> Path:
        return self.data_dir / "cache" / "raw"

    @property
    def cache_db(self) -> Path:
        return self.data_dir / "cache" / "stockrisk.sqlite3"

    @property
    def portfolio_csv(self) -> Path:
        private_portfolio = self.data_dir / "private" / "portfolio.csv"
        if private_portfolio.exists():
            return private_portfolio
        return self.data_dir / "portfolio.csv"

    @property
    def events_week_json(self) -> Path:
        return self.fixtures_dir / "events_week.json"

    @property
    def market_snapshot_json(self) -> Path:
        return self.fixtures_dir / "market_snapshot.json"

    @property
    def sec_ticker_cik_csv(self) -> Path:
        return self.fixtures_dir / "sec_ticker_cik.csv"

    @property
    def sec_submissions_json(self) -> Path:
        return self.fixtures_dir / "sec_submissions.json"

    @property
    def fred_observations_json(self) -> Path:
        return self.fixtures_dir / "fred_observations.json"

    @property
    def official_calendar_json(self) -> Path:
        return self.fixtures_dir / "official_calendar.json"

    @property
    def dart_corp_codes_xml(self) -> Path:
        return self.fixtures_dir / "dart_corp_codes.xml"

    @property
    def dart_filings_json(self) -> Path:
        return self.fixtures_dir / "dart_filings.json"

    @property
    def price_snapshot_json(self) -> Path:
        return self.fixtures_dir / "price_snapshot.json"

    @property
    def etf_holdings_json(self) -> Path:
        return self.fixtures_dir / "etf_holdings.json"

    @property
    def daily_report_md(self) -> Path:
        return self.reports_dir / "daily_report.md"

    @property
    def dashboard_html(self) -> Path:
        return self.reports_dir / "dashboard.html"

    @property
    def alerts_report_md(self) -> Path:
        return self.reports_dir / "alerts.md"

    @property
    def verification_report_md(self) -> Path:
        return self.reports_dir / "verification_report.md"

    @property
    def readable_log(self) -> Path:
        return self.logs_dir / "stockrisk.log"

    @property
    def event_log(self) -> Path:
        return self.logs_dir / "stockrisk-events.jsonl"

    def ensure_runtime_dirs(self) -> None:
        for path in [
            self.data_dir,
            self.fixtures_dir,
            self.reports_dir,
            self.logs_dir,
            self.data_dir / "cache",
            self.raw_cache_dir,
            self.data_dir / "private",
            self.data_dir / "inbox",
            self.data_dir / "history",
        ]:
            path.mkdir(parents=True, exist_ok=True)
