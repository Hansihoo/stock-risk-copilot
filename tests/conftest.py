from __future__ import annotations

import json
from pathlib import Path


def write_sample_project(root: Path) -> None:
    data_dir = root / "data"
    fixtures_dir = data_dir / "fixtures"
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    (root / "reports").mkdir(parents=True, exist_ok=True)
    (root / "logs").mkdir(parents=True, exist_ok=True)

    (data_dir / "portfolio.csv").write_text(
        "\n".join(
            [
                "ticker,name,market,sector,theme,weight,currency",
                "005930,삼성전자,KR,반도체,반도체/AI,30,KRW",
                "000660,SK하이닉스,KR,반도체,반도체/AI,20,KRW",
                "NVDA,NVIDIA,US,반도체,반도체/AI,20,USD",
                "AAPL,Apple,US,기술주,빅테크,10,USD",
                "MSFT,Microsoft,US,기술주,빅테크,20,USD",
            ]
        ),
        encoding="utf-8",
    )
    (fixtures_dir / "events_week.json").write_text(
        json.dumps(
            {
                "as_of": "2026-06-13",
                "events": [
                    {
                        "date": "2026-06-15",
                        "name": "미국 CPI 발표",
                        "category": "macro",
                        "region": "US",
                        "importance": "high",
                        "summary": "물가 지표가 예상보다 높으면 금리 부담이 커질 수 있습니다.",
                        "affected_themes": ["반도체/AI", "빅테크"],
                        "affected_sectors": ["반도체", "기술주"],
                        "check_items": ["CPI 예상치와 실제치", "미국 10년물 금리"],
                    }
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (fixtures_dir / "market_snapshot.json").write_text(
        json.dumps(
            {
                "as_of": "2026-06-13T09:00:00+09:00",
                "indicators": [
                    {
                        "name": "VIX",
                        "value": 23.0,
                        "previous": 18.0,
                        "unit": "index",
                        "risk_signal": "elevated",
                        "summary": "시장 변동성 지표가 높습니다.",
                        "check_item": "VIX 안정 여부",
                    }
                ],
                "missing": ["뉴스 감성 데이터"],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (fixtures_dir / "sec_ticker_cik.csv").write_text(
        "\n".join(
            [
                "ticker,cik,name",
                "NVDA,0001045810,NVIDIA",
                "AAPL,0000320193,Apple",
                "MSFT,0000789019,Microsoft",
            ]
        ),
        encoding="utf-8",
    )
    (fixtures_dir / "sec_submissions.json").write_text(
        json.dumps(
            {
                "as_of": "2026-06-13T09:00:00+09:00",
                "submissions": {
                    "NVDA": {
                        "cik": "0001045810",
                        "name": "NVIDIA CORP",
                        "filings": {
                            "recent": {
                                "accessionNumber": ["0001045810-26-000123"],
                                "filingDate": ["2026-06-12"],
                                "reportDate": ["2026-06-12"],
                                "form": ["8-K"],
                                "primaryDocument": ["nvda-20260612.htm"],
                                "primaryDocDescription": ["Current report"],
                            }
                        },
                    },
                    "AAPL": {
                        "cik": "0000320193",
                        "name": "Apple Inc.",
                        "filings": {
                            "recent": {
                                "accessionNumber": ["0000320193-26-000077"],
                                "filingDate": ["2026-06-02"],
                                "reportDate": ["2026-05-30"],
                                "form": ["10-Q"],
                                "primaryDocument": ["aapl-20260530.htm"],
                                "primaryDocDescription": ["Quarterly report"],
                            }
                        },
                    },
                    "MSFT": {
                        "cik": "0000789019",
                        "name": "MICROSOFT CORP",
                        "filings": {
                            "recent": {
                                "accessionNumber": ["0000789019-26-000088"],
                                "filingDate": ["2026-06-10"],
                                "reportDate": ["2026-06-10"],
                                "form": ["8-K"],
                                "primaryDocument": ["msft-20260610.htm"],
                                "primaryDocDescription": ["Current report"],
                            }
                        },
                    },
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (fixtures_dir / "fred_observations.json").write_text(
        json.dumps(
            {
                "as_of": "2026-06-13T09:00:00+09:00",
                "series": {
                    "DGS10": {
                        "name": "미국 10년물 금리",
                        "unit": "%",
                        "observations": [
                            {"date": "2026-06-12", "value": "4.45"},
                            {"date": "2026-06-11", "value": "4.22"},
                        ],
                    },
                    "FEDFUNDS": {
                        "name": "미국 기준금리",
                        "unit": "%",
                        "observations": [
                            {"date": "2026-05-01", "value": "4.75"},
                            {"date": "2026-04-01", "value": "4.75"},
                        ],
                    },
                    "CPIAUCSL": {
                        "name": "미국 CPI 지수",
                        "unit": "index",
                        "observations": [
                            {"date": "2026-05-01", "value": "324.2"},
                            {"date": "2026-04-01", "value": "323.8"},
                        ],
                    },
                    "UNRATE": {
                        "name": "미국 실업률",
                        "unit": "%",
                        "observations": [
                            {"date": "2026-05-01", "value": "4.2"},
                            {"date": "2026-04-01", "value": "4.1"},
                        ],
                    },
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (fixtures_dir / "official_calendar.json").write_text(
        json.dumps(
            {
                "as_of": "2026-06-13T09:00:00+09:00",
                "events": [
                    {
                        "date": "2026-06-15",
                        "name": "미국 CPI 발표",
                        "category": "macro",
                        "region": "US",
                        "importance": "high",
                        "summary": "물가 지표가 예상보다 높으면 금리 부담이 커질 수 있습니다.",
                        "affected_themes": ["반도체/AI", "빅테크"],
                        "affected_sectors": ["반도체", "기술주"],
                        "check_items": ["CPI 예상치와 실제치", "미국 10년물 금리"],
                    },
                    {
                        "date": "2026-06-17",
                        "name": "FOMC 금리 결정",
                        "category": "macro",
                        "region": "US",
                        "importance": "high",
                        "summary": "연준의 금리 전망은 기술주와 성장주 할인율에 영향을 줍니다.",
                        "affected_themes": ["반도체/AI", "빅테크"],
                        "affected_sectors": ["반도체", "기술주"],
                        "check_items": ["점도표", "파월 기자회견"],
                    },
                    {
                        "date": "2026-06-26",
                        "name": "미국 PCE 발표",
                        "category": "macro",
                        "region": "US",
                        "importance": "medium",
                        "summary": "7일 horizon 밖 fixture입니다.",
                        "affected_themes": ["빅테크"],
                        "affected_sectors": ["기술주"],
                        "check_items": ["PCE 물가"],
                    },
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (fixtures_dir / "dart_corp_codes.xml").write_text(
        "\n".join(
            [
                '<?xml version="1.0" encoding="UTF-8"?>',
                "<result>",
                "  <list>",
                "    <corp_code>00126380</corp_code>",
                "    <corp_name>삼성전자</corp_name>",
                "    <stock_code>005930</stock_code>",
                "    <modify_date>20240601</modify_date>",
                "  </list>",
                "  <list>",
                "    <corp_code>00164779</corp_code>",
                "    <corp_name>SK하이닉스</corp_name>",
                "    <stock_code>000660</stock_code>",
                "    <modify_date>20240601</modify_date>",
                "  </list>",
                "</result>",
            ]
        ),
        encoding="utf-8",
    )
    (fixtures_dir / "dart_filings.json").write_text(
        json.dumps(
            {
                "as_of": "2026-06-13T09:00:00+09:00",
                "filings": {
                    "005930": {
                        "status": "000",
                        "message": "정상",
                        "list": [
                            {
                                "corp_code": "00126380",
                                "corp_name": "삼성전자",
                                "stock_code": "005930",
                                "report_nm": "주요사항보고서(자기주식취득결정)",
                                "rcept_no": "20260612000123",
                                "rcept_dt": "20260612",
                            }
                        ],
                    },
                    "000660": {
                        "status": "000",
                        "message": "정상",
                        "list": [
                            {
                                "corp_code": "00164779",
                                "corp_name": "SK하이닉스",
                                "stock_code": "000660",
                                "report_nm": "분기보고서",
                                "rcept_no": "20260610000456",
                                "rcept_dt": "20260610",
                            }
                        ],
                    },
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (fixtures_dir / "price_snapshot.json").write_text(
        json.dumps(
            {
                "as_of": "2026-06-13T09:00:00+09:00",
                "source": "fixture",
                "prices": [
                    {
                        "symbol": "USD/KRW",
                        "name": "US Dollar Korean Won",
                        "market": "FX",
                        "currency": "KRW",
                        "price": 1527.0,
                        "previous": 1518.0,
                        "as_of": "2026-06-13T09:00:00+09:00",
                        "source": "fixture",
                    },
                    {
                        "symbol": "AMZN",
                        "name": "Amazon",
                        "market": "US",
                        "currency": "USD",
                        "price": 238.55,
                        "previous": 212.4379,
                        "as_of": "2026-06-13T09:00:00+09:00",
                        "source": "fixture",
                    },
                    {
                        "symbol": "NVDA",
                        "name": "NVIDIA",
                        "market": "US",
                        "currency": "USD",
                        "price": 205.0,
                        "previous": 180.0,
                        "as_of": "2026-06-13T09:00:00+09:00",
                        "source": "fixture",
                    },
                    {
                        "symbol": "QQQ",
                        "name": "Invesco QQQ Trust",
                        "market": "US",
                        "currency": "USD",
                        "price": 721.34,
                        "previous": 687.6499,
                        "as_of": "2026-06-13T09:00:00+09:00",
                        "source": "fixture",
                    },
                    {
                        "symbol": "MSFT",
                        "name": "Microsoft",
                        "market": "US",
                        "currency": "USD",
                        "price": 390.74,
                        "previous": 409.2733,
                        "as_of": "2026-06-13T09:00:00+09:00",
                        "source": "fixture",
                    },
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (fixtures_dir / "etf_holdings.json").write_text(
        json.dumps(
            {
                "as_of": "2026-06-13T09:00:00+09:00",
                "source": "fixture",
                "etfs": {
                    "QQQ": {
                        "name": "Invesco QQQ Trust",
                        "holdings": [
                            {
                                "ticker": "NVDA",
                                "name": "NVIDIA",
                                "sector": "반도체",
                                "theme": "반도체/AI",
                                "weight": 8.8,
                            },
                            {
                                "ticker": "MSFT",
                                "name": "Microsoft",
                                "sector": "기술주",
                                "theme": "빅테크",
                                "weight": 8.1,
                            },
                            {
                                "ticker": "AAPL",
                                "name": "Apple",
                                "sector": "기술주",
                                "theme": "빅테크",
                                "weight": 7.2,
                            },
                        ],
                    },
                    "SMH": {
                        "name": "VanEck Semiconductor ETF",
                        "holdings": [
                            {
                                "ticker": "NVDA",
                                "name": "NVIDIA",
                                "sector": "반도체",
                                "theme": "반도체/AI",
                                "weight": 19.5,
                            },
                            {
                                "ticker": "TSM",
                                "name": "TSMC",
                                "sector": "반도체",
                                "theme": "반도체/AI",
                                "weight": 10.8,
                            },
                        ],
                    },
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
