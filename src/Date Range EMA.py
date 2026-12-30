# ======================================================
# BACKTEST VERSION
# EMA TREND FOLLOWING STRATEGY
# ======================================================

# STRATEGY:
# - Opening candle direction determines bias
# - Breakout entry using Entry Threshold
# - Trailing reversal exit using Exit Threshold
# - Position reversal enabled
# - End-of-day square-off

# INDICATORS:
# - EMA Filter (optional)
#   Lower EMA = 8
#   Higher EMA = 11

# - ADX Filter (optional)
#   ADX Threshold = 50

# PARAMETERS:
# - Margin Factor = 0.20
# - Brokerage = ₹20/order
# - Charges Rate = 0.0001

# BACKTEST STRUCTURE:
# - Multi-stock watchlist
# - Multi-threshold testing
# - Separate ledger per stock/parameter pair

# OUTPUT FORMAT:
# "SYMBOL ENTRY,EXIT.xlsx"

# ======================================================

import os
import pandas as pd
import numpy as np
from kiteconnect import KiteConnect
from datetime import datetime

# ======================================================
# FILTER TOGGLES
# ======================================================

USE_EMA_FILTER = True
LOWER_EMA = 8
HIGHER_EMA = 11

USE_ADX_FILTER = False
ADX_THRESHOLD = 50

# ======================================================
# ZERODHA AUTH
# ======================================================

api_key = os.getenv("KITE_API_KEY")
access_token = os.getenv("KITE_ACCESS_TOKEN")

if not api_key or not access_token:
    raise ValueError("Set KITE_API_KEY and KITE_ACCESS_TOKEN")

kite = KiteConnect(api_key=api_key)
kite.set_access_token(access_token)

# ======================================================
# USER INPUTS
# ======================================================

sym = input("Enter the Symbol: ").upper()
symbol_input = f"NSE:{sym}"

start_date = input("Enter start date (YYYY-MM-DD): ")
end_date = input("Enter end date (YYYY-MM-DD): ")

capital_input = input("Enter starting capital (₹): ").replace(",", "")
capital_input = float(capital_input)

print(f"\nRunning BACKTEST for {symbol_input} from {start_date} to {end_date}")

# ======================================================
# STRATEGY PARAMETERS
# ======================================================

THRESHOLD_SETS = [
    {"ENTRY": 1.0, "EXIT": 1.0},
    {"ENTRY": 1.5, "EXIT": 1.5},
]

MARGIN_FACTOR = 0.2

BROKERAGE_PER_ORDER = 20
CHARGES_RATE = 0.0001

# ======================================================
# EXCEL LEDGER SETUP
# ======================================================

output_dir = os.path.join(os.getcwd(), "backtest_results")
os.makedirs(output_dir, exist_ok=True)

sheet_name = "Ledger"

# ======================================================
# DATE LOOP SETUP
# ======================================================

date_range = pd.date_range(start=start_date, end=end_date, freq="B")
instrument_token = kite.ltp(symbol_input)[symbol_input]["instrument_token"]

# ======================================================
# THRESHOLD LOOP
# ======================================================

for thresholds in THRESHOLD_SETS:

    ENTRY_THRESHOLD = thresholds["ENTRY"]
    EXIT_THRESHOLD = thresholds["EXIT"]

    current_capital = capital_input
    ledger_rows = []

    ledger_file = os.path.join(
        output_dir,
        f"{sym} {ENTRY_THRESHOLD:g},{EXIT_THRESHOLD:g}.xlsx"
    )

    print(
        f"\n=========================================="
        f"\nTesting ENTRY: {ENTRY_THRESHOLD} | EXIT: {EXIT_THRESHOLD}"
        f"\n=========================================="
    )

    # ==================================================
    # DATE LOOP
    # ==================================================

    for trade_date in date_range:

        trade_date_str = trade_date.strftime("%Y-%m-%d")

        print(f"\n📅 {trade_date_str} | Capital: ₹{current_capital:,.2f}")

        data = kite.historical_data(
            instrument_token,
            f"{trade_date_str} 09:15:00",
            f"{trade_date_str} 15:30:00",
            "5minute"
        )

        if not data:
            print("⚠️ No data. Skipping.")
            continue

        df = pd.DataFrame(data)

        # ==================================================
        # EMA CALCULATION (IF ENABLED)
        # ==================================================

        if USE_EMA_FILTER:
            df["EMA5"] = df["close"].ewm(
                span=LOWER_EMA,
                adjust=False
            ).mean()

            df["EMA15"] = df["close"].ewm(
                span=HIGHER_EMA,
                adjust=False
            ).mean()

        # ==================================================
        # ADX CALCULATION (IF ENABLED)
        # ==================================================

        if USE_ADX_FILTER:

            df["H-L"] = df["high"] - df["low"]
            df["H-PC"] = abs(df["high"] - df["close"].shift(1))
            df["L-PC"] = abs(df["low"] - df["close"].shift(1))

            df["TR"] = df[["H-L", "H-PC", "L-PC"]].max(axis=1)

            df["+DM"] = np.where(
                (df["high"] - df["high"].shift(1)) >
                (df["low"].shift(1) - df["low"]),
                np.maximum(df["high"] - df["high"].shift(1), 0),
                0
            )

            df["-DM"] = np.where(
                (df["low"].shift(1) - df["low"]) >
                (df["high"] - df["high"].shift(1)),
                np.maximum(df["low"].shift(1) - df["low"], 0),
                0
            )

            df["TR14"] = df["TR"].rolling(14).sum()
            df["+DM14"] = df["+DM"].rolling(14).sum()
            df["-DM14"] = df["-DM"].rolling(14).sum()

            df["+DI"] = 100 * (df["+DM14"] / df["TR14"])
            df["-DI"] = 100 * (df["-DM14"] / df["TR14"])

            df["DX"] = (
                100 * abs(df["+DI"] - df["-DI"]) /
                (df["+DI"] + df["-DI"])
            )

            df["ADX"] = df["DX"].rolling(14).mean()

        # ==================================================
        # DAILY STATE
        # ==================================================

        position = None
        entry_price = None
        peak = None
        bottom = None

        day_pnl = 0.0
        day_charges = 0.0

        first_open = float(df["open"].iloc[0])
        first_close = float(df["close"].iloc[0])

        direction = "BUY" if first_close > first_open else "SELL"

        margin_per_share = first_open * MARGIN_FACTOR
        qty = int(current_capital // margin_per_share)

        if qty <= 0:
            continue

        # ==================================================
        # INTRADAY LOOP
        # ==================================================

        for i in range(1, len(df)):

            price = float(df["close"].iloc[i])

            ema_condition_long = True
            ema_condition_short = True
            adx_condition = True

            if USE_EMA_FILTER:

                ema5 = df["EMA5"].iloc[i]
                ema15 = df["EMA15"].iloc[i]

                ema_condition_long = ema5 > ema15
                ema_condition_short = ema15 > ema5

            if USE_ADX_FILTER:

                adx = df["ADX"].iloc[i]
                adx_condition = adx > ADX_THRESHOLD

            # ================= ENTRY =================

            if position is None:

                if (
                    direction == "BUY"
                    and price >= first_open + ENTRY_THRESHOLD
                    and ema_condition_long
                    and adx_condition
                ):

                    position = "LONG"
                    entry_price = price
                    peak = price

                    day_charges += BROKERAGE_PER_ORDER

                elif (
                    direction == "SELL"
                    and price <= first_open - ENTRY_THRESHOLD
                    and ema_condition_short
                    and adx_condition
                ):

                    position = "SHORT"
                    entry_price = price
                    bottom = price

                    day_charges += BROKERAGE_PER_ORDER

            # ================= LONG MANAGEMENT =================

            elif position == "LONG":

                peak = max(peak, price)

                if (
                    price <= peak - EXIT_THRESHOLD
                    and price <= entry_price + 1
                ):

                    pnl = (price - entry_price) * qty
                    turnover = (price + entry_price) * qty

                    charges = (
                        BROKERAGE_PER_ORDER
                        + turnover * CHARGES_RATE
                    )

                    day_pnl += pnl - charges
                    day_charges += charges

                    position = "SHORT"
                    entry_price = price
                    bottom = price

                    day_charges += BROKERAGE_PER_ORDER

            # ================= SHORT MANAGEMENT =================

            elif position == "SHORT":

                bottom = min(bottom, price)

                if (
                    price >= bottom + EXIT_THRESHOLD
                    and price >= entry_price - 1
                ):

                    pnl = (entry_price - price) * qty
                    turnover = (price + entry_price) * qty

                    charges = (
                        BROKERAGE_PER_ORDER
                        + turnover * CHARGES_RATE
                    )

                    day_pnl += pnl - charges
                    day_charges += charges

                    position = "LONG"
                    entry_price = price
                    peak = price

                    day_charges += BROKERAGE_PER_ORDER

        # ==================================================
        # EOD EXIT
        # ==================================================

        if position:

            price = float(df["close"].iloc[-1])

            pnl = (
                (price - entry_price) * qty
                if position == "LONG"
                else (entry_price - price) * qty
            )

            turnover = (price + entry_price) * qty

            charges = (
                BROKERAGE_PER_ORDER
                + turnover * CHARGES_RATE
            )

            day_pnl += pnl - charges
            day_charges += charges

        final_capital = current_capital + day_pnl

        ledger_rows.append({
            "Date": trade_date_str,
            "Symbol": sym,
            "Starting Capital": current_capital,
            "Final Capital": final_capital,
            "Day PnL (After Charges)": day_pnl,
            "Total Charges": day_charges
        })

        print(
            f"✅ PnL: ₹{day_pnl:,.2f} "
            f"| Capital: ₹{final_capital:,.2f}"
        )

        current_capital = final_capital

    # ==================================================
    # SAVE LEDGER
    # ==================================================

    ledger_df = pd.DataFrame(ledger_rows)

    if os.path.exists(ledger_file):

        existing = pd.read_excel(
            ledger_file,
            sheet_name=sheet_name
        )

        ledger_df = pd.concat(
            [existing, ledger_df],
            ignore_index=True
        )

    with pd.ExcelWriter(ledger_file, engine="openpyxl") as writer:

        ledger_df.to_excel(
            writer,
            sheet_name=sheet_name,
            index=False
        )

    print("\n📊 BACKTEST COMPLETE")
    print("Ledger saved at:", ledger_file)