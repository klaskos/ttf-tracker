Python
import json
import os
from datetime import datetime
import yfinance as yf
import pandas as pd

def fetch_and_process():
    # Λήψη ιστορικών ημερήσιων τιμών TTF Front-Month (€/MWh)
    ticker = yf.Ticker("TTF=F")
    df = ticker.history(start="2020-01-01")
    
    if df.empty:
        raise ValueError("Δεν επιστράφηκαν δεδομένα από το Yahoo Finance.")

    # Καθαρισμός index και κενών τιμών
    df = df[["Close"]].dropna()
    df.index = df.index.tz_localize(None)
    df["YearMonth"] = df.index.to_period("M")

    # 1. Ιστορικά μηνιαία δεδομένα (2020 - σήμερα)
    monthly = df.groupby("YearMonth")["Close"].agg(["mean", "count"]).reset_index()
    latest_period = df["YearMonth"].max()

    historical_monthly = []
    for _, row in monthly.iterrows():
        historical_monthly.append({
            "month": str(row["YearMonth"]),
            "avg": round(float(row["mean"]), 2),
            "days": int(row["count"]),
            "is_current": bool(row["YearMonth"] == latest_period)
        })

    # 2. Εξέλιξη τρέχοντος (τελευταίου ενεργού) μήνα ανά εργάσιμη ημέρα
    current_df = df[df["YearMonth"] == latest_period].copy()
    current_df["RunningAvg"] = current_df["Close"].expanding().mean()

    current_month_daily = []
    for date, row in current_df.iterrows():
        current_month_daily.append({
            "date": date.strftime("%Y-%m-%d"),
            "close": round(float(row["Close"]), 2),
            "running_avg": round(float(row["RunningAvg"]), 2)
        })

    # Σύνοψη για τις κάρτες (KPIs)
    prev_month_avg = historical_monthly[-2]["avg"] if len(historical_monthly) >= 2 else None
    curr_avg = current_month_daily[-1]["running_avg"]
    last_close = current_month_daily[-1]["close"]

    output = {
        "updated_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
        "current_month_label": str(latest_period),
        "summary": {
            "current_avg_mwh": curr_avg,
            "current_avg_kwh": round(curr_avg / 1000, 4),
            "last_close_mwh": last_close,
            "last_date": current_month_daily[-1]["date"],
            "trading_days": len(current_month_daily),
            "prev_month_avg_mwh": prev_month_avg
        },
        "historical_monthly": historical_monthly,
        "current_month_daily": current_month_daily
    }

    os.makedirs("data", exist_ok=True)
    with open("data/ttf_data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Επιτυχής ενημέρωση! Τρέχων μήνας: {latest_period} | Μέσος όρος: {curr_avg} €/MWh")

if __name__ == "__main__":
    fetch_and_process()
