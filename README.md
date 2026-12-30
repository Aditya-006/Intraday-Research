# Intraday Quantitative Trading Research

## Overview

A Python-based quantitative research and historical backtesting project exploring an EMA-based intraday trend-following strategy using historical market data.

The project retrieves historical 5-minute market data through the Zerodha Kite Connect API, applies configurable strategy parameters and records performance in Excel.

## Strategy

- Opening candle direction determines initial market bias.
- Breakout-based entry using a configurable entry threshold.
- Trailing reversal exit using a configurable exit threshold.
- Optional EMA trend filter.
- Optional ADX filter.
- Position reversal enabled.
- End-of-day position square-off.

## Technologies

- Python
- Pandas
- NumPy
- Zerodha Kite Connect API
- OpenPyXL
- Microsoft Excel

## Project Structure

```text
Intraday-Research/
├── src/
│   └── Date Range EMA.py
├── sample_data/
│   └── Trading_Research_Report.xlsx
├── screenshots/
├── README.md
├── requirements.txt
├── .gitignore
└── LICENSE
```

## Installation

Clone or download the repository.

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the following environment variables:

```text
KITE_API_KEY
KITE_ACCESS_TOKEN
```

Run the Python script:

```bash
python "src/Date Range EMA.py"
```

Enter the requested stock symbol, date range and starting capital.

## Output

The program generates Excel workbooks containing:

- Trading dates
- Starting capital
- Final capital
- Daily P&L after charges
- Total transaction charges

A sample research report is provided in `sample_data`.

## Research Limitations

This project is an experimental historical backtesting implementation.

Important limitations:

- Uses historical market data rather than live execution.
- Simulates trades using candle closing prices.
- Uses simplified transaction-cost assumptions.
- Does not fully model slippage, liquidity or market impact.
- Results depend on the selected stock, date range and parameters.
- Historical performance does not establish future profitability.

The implementation has not been independently validated for live trading and should not be considered production-ready.

## Purpose

The project demonstrates the application of Python, quantitative analysis, historical backtesting and automated financial data processing to intraday trading research.

## Licence

Copyright (c) 2026 Aditya Santhosh.

All Rights Reserved.

This repository is proprietary. No permission is granted to copy, modify, distribute, publish or commercially exploit its source code, documentation, datasets, spreadsheets or research methodology without prior written permission from the copyright holder.

See the `LICENSE` file for details.