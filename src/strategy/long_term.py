import pandas as pd


def add_long_term_trend(data: pd.DataFrame, short_window: int = 50, long_window: int = 200,
                         column: str = "Close") -> pd.DataFrame:
    """
    Adds long-term trend columns based on 50-day and 200-day moving averages.

    This is a different lens than short-term RSI signals:
      - Short-term signals (signals.py) react to recent momentum -> good for "act this week"
      - Long-term trend (this file) looks at the broader multi-month picture -> "worth holding for months"

    Adds two columns:
      "MA_50"  -> 50-day moving average  (the "recent" trend line)
      "MA_200" -> 200-day moving average (the "established" trend line)
    """
    data[f"MA_{short_window}"] = data[column].rolling(window=short_window).mean()
    data[f"MA_{long_window}"] = data[column].rolling(window=long_window).mean()
    return data


def add_long_term_signal(data: pd.DataFrame, short_window: int = 50, long_window: int = 200) -> pd.DataFrame:
    """
    Generates a long-term strategy call using the GOLDEN CROSS / DEATH CROSS,
    a well-known real-world long-term trend indicator.

    GOLDEN CROSS -> MA_50 crosses ABOVE MA_200
                     historically signals the start of a long-term uptrend -> BUY (long-term)

    DEATH CROSS  -> MA_50 crosses BELOW MA_200
                     historically signals the start of a long-term downtrend -> SELL (long-term)

    HOLD         -> no crossover today; we just stay with the existing long-term position

    We ALSO track the simpler "current trend position":
      is price currently above or below MA_200 right now (regardless of crossovers)?
      This is useful context even on days with no fresh crossover.
    """
    short_col = f"MA_{short_window}"
    long_col = f"MA_{long_window}"

    short_yesterday = data[short_col].shift(1)
    long_yesterday = data[long_col].shift(1)

    golden_cross = (short_yesterday <= long_yesterday) & (data[short_col] > data[long_col])
    death_cross = (short_yesterday >= long_yesterday) & (data[short_col] < data[long_col])

    long_term_signal = pd.Series("HOLD", index=data.index)
    long_term_signal[golden_cross] = "LONG_TERM_BUY"
    long_term_signal[death_cross] = "LONG_TERM_SELL"

    data["LongTermSignal"] = long_term_signal
    data["TrendPosition"] = data.apply(
        lambda row: "ABOVE_200DMA" if pd.notna(row[long_col]) and row["Close"] > row[long_col]
        else ("BELOW_200DMA" if pd.notna(row[long_col]) else "INSUFFICIENT_DATA"),
        axis=1
    )
    return data


def get_long_term_summary(data: pd.DataFrame) -> dict:
    """Returns today's long-term picture as a clean summary dict."""
    latest = data.iloc[-1]
    return {
        "date": str(latest["Date"]),
        "close": round(float(latest["Close"]), 2),
        "ma_50": round(float(latest["MA_50"]), 2) if pd.notna(latest["MA_50"]) else None,
        "ma_200": round(float(latest["MA_200"]), 2) if pd.notna(latest["MA_200"]) else None,
        "trend_position": latest["TrendPosition"],
        "long_term_signal": latest["LongTermSignal"],
    }


if __name__ == "__main__":
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), "..", "data"))
    from fetcher import fetch_stock_data

    test_symbols = ["AAPL", "MSFT", "TSLA", "RELIANCE.NS", "BARC.L"]

    for symbol in test_symbols:
        try:
            # need 2 years of data so the 200-day average has enough history
            df = fetch_stock_data(symbol, period="2y")
            df = add_long_term_trend(df)
            df = add_long_term_signal(df)

            summary = get_long_term_summary(df)
            print(f"{symbol:15s} -> {summary}")

        except Exception as e:
            print(f"{symbol:15s} -> ERROR: {e}")