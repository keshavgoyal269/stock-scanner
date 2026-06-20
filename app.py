import streamlit as st
import sys
import os
from streamlit_autorefresh import st_autorefresh

# tell Python where to find our src/ code
sys.path.append(os.path.join(os.path.dirname(__file__), "src", "data"))
sys.path.append(os.path.join(os.path.dirname(__file__), "src", "strategy"))

from fetcher import fetch_stock_data
from indicators import add_moving_average, add_rsi
from signals import add_signals, get_latest_signal, get_recent_signal_events
from long_term import add_long_term_trend, add_long_term_signal, get_long_term_summary


# ---- page setup ----
st.set_page_config(page_title="Global Stock Scanner", layout="wide")

# auto-refresh the whole page every 60 seconds, no manual reload needed
st_autorefresh(interval=60 * 1000, key="auto_refresh")

st.title("📊 Global Stock Scanner")
st.caption("Live data across US, India, and UK markets — short-term signals + long-term trend.")
st.caption("🔄 Auto-refreshes every 60 seconds.")


# ---- which stocks we scan ----
WATCHLIST = [
    ("Apple (US)", "AAPL"),
    ("Microsoft (US)", "MSFT"),
    ("Tesla (US)", "TSLA"),
    ("Nvidia (US)", "NVDA"),
    ("Reliance (India)", "RELIANCE.NS"),
    ("Tata Steel (India)", "TATASTEEL.NS"),
    ("Infosys (India)", "INFY.NS"),
    ("Barclays (UK)", "BARC.L"),
]


def price_arrow(change_percent: float) -> str:
    """Returns a colored up/down arrow based on price change."""
    if change_percent > 0:
        return f'<span style="color:#16a34a; font-weight:bold;">▲ {change_percent:.2f}%</span>'
    elif change_percent < 0:
        return f'<span style="color:#dc2626; font-weight:bold;">▼ {change_percent:.2f}%</span>'
    else:
        return f'<span style="color:#6b7280;">▬ {change_percent:.2f}%</span>'


def signal_badge(signal: str) -> str:
    """Colored badge for BUY / SELL / HOLD text."""
    colors = {"BUY": "#16a34a", "SELL": "#dc2626", "HOLD": "#6b7280"}
    color = colors.get(signal, "#6b7280")
    return f'<span style="background-color:{color}; color:white; padding:2px 10px; border-radius:6px; font-weight:bold;">{signal}</span>'


@st.cache_data(ttl=300)  # cache for 5 minutes so we don't re-fetch on every refresh
def load_stock_data(symbol: str):
    """Fetches and processes everything we need for one stock."""
    df_short = fetch_stock_data(symbol, period="1y")
    df_short = add_moving_average(df_short, window=20)
    df_short = add_rsi(df_short, window=14)
    df_short = add_signals(df_short)
    short_summary = get_latest_signal(df_short)
    recent_events = get_recent_signal_events(df_short, lookback_days=120)

    df_long = fetch_stock_data(symbol, period="2y")
    df_long = add_long_term_trend(df_long)
    df_long = add_long_term_signal(df_long)
    long_summary = get_long_term_summary(df_long)

    last_two = df_short["Close"].iloc[-2:]
    change_percent = ((last_two.iloc[-1] - last_two.iloc[0]) / last_two.iloc[0]) * 100

    row = {
        "price": short_summary["close"],
        "change_percent": change_percent,
        "rsi": short_summary["rsi"],
        "short_signal": short_summary["signal"],
        "trend_position": long_summary["trend_position"],
        "long_signal": long_summary["long_term_signal"],
    }
    return row, recent_events


# ---- build the table ----
st.subheader("Watchlist")

header_cols = st.columns([2, 1.2, 1.2, 1, 1.3, 1.6, 1.6])
headers = ["Stock", "Price", "Change", "RSI", "Short-Term", "Long-Term Trend", "Long-Term Signal"]
for col, h in zip(header_cols, headers):
    col.markdown(f"**{h}**")

st.divider()

for display_name, symbol in WATCHLIST:
    try:
        row, recent_events = load_stock_data(symbol)
        cols = st.columns([2, 1.2, 1.2, 1, 1.3, 1.6, 1.6])

        cols[0].write(display_name)
        cols[1].write(f"{row['price']:.2f}")
        cols[2].markdown(price_arrow(row["change_percent"]), unsafe_allow_html=True)
        cols[3].write(f"{row['rsi']:.1f}" if row["rsi"] is not None else "—")
        cols[4].markdown(signal_badge(row["short_signal"]), unsafe_allow_html=True)
        cols[5].write(row["trend_position"].replace("_", " ").title())

        long_signal_display = row["long_signal"].replace("LONG_TERM_", "")
        cols[6].markdown(signal_badge(long_signal_display), unsafe_allow_html=True)

        # recent signal history, collapsed by default
        if not recent_events.empty:
            with st.expander(f"📜 Recent signal history for {display_name} ({len(recent_events)} events)"):
                st.dataframe(recent_events, use_container_width=True, hide_index=True)
        else:
            with st.expander(f"📜 Recent signal history for {display_name}"):
                st.write("No BUY/SELL crossovers in the last 120 days.")

    except Exception as e:
        st.error(f"{display_name} ({symbol}) -> could not load data: {e}")

st.divider()
st.caption("Short-term signal: RSI crossover (oversold/overbought reversal). "
           "Long-term trend: position vs 200-day average + Golden/Death Cross.")
st.caption("This is a free prototype for educational purposes only — not financial advice.")