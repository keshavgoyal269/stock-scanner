import pandas as pd


def add_signals(data: pd.DataFrame, rsi_column: str = "RSI_14",
                 oversold: float = 30, overbought: float = 70) -> pd.DataFrame:
    """
    Generates BUY / SELL / HOLD using RSI CROSSOVERS (today vs yesterday),
    not just today's snapshot value.

    BUY  -> RSI was below `oversold` yesterday, and crosses back ABOVE it today.
            (momentum turning up from an oversold dip)

    SELL -> RSI was above `overbought` yesterday, and crosses back BELOW it today.
            (momentum turning down from an overbought peak)

    HOLD -> no crossover today.

    Why crossovers instead of "is RSI currently low/high right now":
      RSI can sit below 30 for many days during a real downtrend. Signalling
      BUY on every one of those days would mean buying again and again while
      the price keeps falling. A crossover only fires once, at the moment
      momentum actually turns - which is the actionable moment.
    """
    rsi = data[rsi_column]
    rsi_yesterday = rsi.shift(1)  # shift(1) = "yesterday's value, lined up against today's row"

    crossed_up_from_oversold = (rsi_yesterday < oversold) & (rsi >= oversold)
    crossed_down_from_overbought = (rsi_yesterday > overbought) & (rsi <= overbought)

    signals = pd.Series("HOLD", index=data.index)
    signals[crossed_up_from_oversold] = "BUY"
    signals[crossed_down_from_overbought] = "SELL"

    data["Signal"] = signals
    return data


def get_latest_signal(data: pd.DataFrame) -> dict:
    """Returns just the most recent day's signal as a clean summary dict."""
    latest = data.iloc[-1]
    return {
        "date": str(latest["Date"]),
        "close": round(float(latest["Close"]), 2),
        "rsi": round(float(latest["RSI_14"]), 2) if pd.notna(latest["RSI_14"]) else None,
        "signal": latest["Signal"],
    }


def get_recent_signal_events(data: pd.DataFrame, lookback_days: int = 60) -> pd.DataFrame:
    """
    Returns only the rows where an actual BUY or SELL fired, within the
    last `lookback_days` rows. Useful for proving the logic actually triggers,
    instead of scrolling through a long table full of HOLD.
    """
    recent = data.tail(lookback_days)
    events = recent[recent["Signal"] != "HOLD"]
    return events[["Date", "Close", "RSI_14", "Signal"]]


if __name__ == "__main__":
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), "..", "data"))
    from fetcher import fetch_stock_data
    from indicators import add_moving_average, add_rsi

    test_symbols = ["AAPL", "MSFT", "TSLA", "NVDA", "GOOGL",
                     "RELIANCE.NS", "TATASTEEL.NS", "INFY.NS",
                     "BARC.L", "HSBA.L"]

    for symbol in test_symbols:
        try:
            df = fetch_stock_data(symbol, period="1y")
            df = add_moving_average(df, window=20)
            df = add_rsi(df, window=14)
            df = add_signals(df)

            latest = get_latest_signal(df)
            print(f"\n{symbol:15s} -> TODAY: {latest}")

            events = get_recent_signal_events(df, lookback_days=120)
            if events.empty:
                print(f"{symbol:15s} -> no BUY/SELL crossovers in the last 120 days")
            else:
                print(f"{symbol:15s} -> recent crossover events:")
                print(events.to_string(index=False))

        except Exception as e:
            print(f"{symbol:15s} -> ERROR: {e}")