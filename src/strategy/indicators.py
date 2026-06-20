import pandas as pd


def add_moving_average(data: pd.DataFrame, window: int = 20, column: str = "Close") -> pd.DataFrame:
    """
    Adds a moving average column to the data.

    A moving average is just: "average closing price over the last `window` days."
    It smooths out daily noise so we can see the underlying trend.

    Example: window=20 means "average of the last 20 days' closing prices,
    recalculated fresh for every single day in the data."

    Adds a new column named e.g. "MA_20".
    """
    col_name = f"MA_{window}"
    data[col_name] = data[column].rolling(window=window).mean()
    return data


def add_rsi(data: pd.DataFrame, window: int = 14, column: str = "Close") -> pd.DataFrame:
    """
    Adds RSI (Relative Strength Index) to the data. Scale: 0 to 100.

    How it works, in plain terms:
      - Look at price changes day over day.
      - Separate the "up days" (gains) from the "down days" (losses).
      - Compare average gain vs average loss over the last `window` days.
      - If gains have dominated -> RSI is high (closer to 100) -> "overbought"
        (price may have risen too fast, could be due for a pullback)
      - If losses have dominated -> RSI is low (closer to 0) -> "oversold"
        (price may have fallen too fast, could be due for a bounce)

    Common thresholds (industry standard, we'll reuse these later):
      RSI > 70 -> overbought
      RSI < 30 -> oversold

    Adds a new column named "RSI_14" (or whatever window you pick).
    """
    delta = data[column].diff()  # day-over-day price change

    gains = delta.where(delta > 0, 0.0)   # keep only positive changes, else 0
    losses = -delta.where(delta < 0, 0.0)  # keep only negative changes (as positive numbers), else 0

    avg_gain = gains.rolling(window=window).mean()
    avg_loss = losses.rolling(window=window).mean()

    relative_strength = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + relative_strength))

    col_name = f"RSI_{window}"
    data[col_name] = rsi
    return data


if __name__ == "__main__":
    # quick manual test using data we already know how to fetch
    import sys
    import os
    sys.path.append(os.path.join(os.path.dirname(__file__), "..", "data"))
    from fetcher import fetch_stock_data

    df = fetch_stock_data("AAPL", period="3mo")
    df = add_moving_average(df, window=20)
    df = add_rsi(df, window=14)

    print(df.tail(10)[["Date", "Close", "MA_20", "RSI_14"]])