import yfinance as yf
import pandas as pd


def fetch_stock_data(symbol: str, period: str = "6mo", interval: str = "1d") -> pd.DataFrame:
    """
    Fetch historical price data for any global stock symbol.

    symbol examples:
      "AAPL"        -> Apple, US market (NASDAQ)
      "RELIANCE.NS" -> Reliance Industries, India (NSE)
      "TATASTEEL.BO"-> Tata Steel, India (BSE)
      "BARC.L"      -> Barclays, UK (LSE)
      "7203.T"      -> Toyota, Japan (Tokyo)

    period: how far back -> "1mo", "6mo", "1y", "5y", "max"
    interval: candle size -> "1d" (daily), "1h" (hourly), "1wk" (weekly)
    """
    ticker = yf.Ticker(symbol)
    data = ticker.history(period=period, interval=interval)

    if data.empty:
        raise ValueError(f"No data returned for symbol '{symbol}'. Check the symbol/exchange suffix.")

    data = data.reset_index()
    return data


def fetch_latest_price(symbol: str) -> float:
    """Quick helper: just the most recent closing price."""
    data = fetch_stock_data(symbol, period="5d", interval="1d")
    return float(data["Close"].iloc[-1])


if __name__ == "__main__":
    # quick manual test across a few different global markets
    test_symbols = ["AAPL", "RELIANCE.NS", "BARC.L"]

    for sym in test_symbols:
        try:
            df = fetch_stock_data(sym, period="1mo")
            print(f"\n{sym} -> last 3 rows:")
            print(df.tail(3)[["Date", "Open", "High", "Low", "Close", "Volume"]])
        except Exception as e:
            print(f"{sym} -> ERROR: {e}")