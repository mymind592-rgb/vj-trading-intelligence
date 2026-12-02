import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from datetime import datetime, timezone

st.set_page_config(page_title="VJ Trading Intelligence", page_icon="📈", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.2rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {background: rgba(120,120,120,.08); padding: 12px; border-radius: 10px;}
.small-note {font-size: .82rem; color: #888;}
</style>
""", unsafe_allow_html=True)

st.title("📈 VJ Trading Intelligence")
st.caption("Personal market research dashboard | MVP v1.0 | India + global markets")

with st.sidebar:
    st.header("Workspace")
    market = st.selectbox("Instrument", [
        "NIFTY 50", "BANK NIFTY", "SENSEX", "FIN NIFTY", "Individual stock", "Global index"
    ])
    st.info("Data status: Demo data or user-uploaded files. No live exchange feed is connected.")
    st.markdown("---")
    st.subheader("Upload historical price CSV")
    price_file = st.file_uploader("OHLCV CSV", type=["csv"], key="price")
    st.caption("Required columns: Date, Open, High, Low, Close. Volume is optional.")
    st.markdown("---")
    st.subheader("Upload options-chain CSV")
    option_file = st.file_uploader("Options CSV", type=["csv"], key="options")
    st.caption("Required: Strike, Call_OI, Put_OI. Optional: Call_OI_Change, Put_OI_Change, Call_Volume, Put_Volume, Call_IV, Put_IV.")
    st.markdown("---")
    use_demo = st.toggle("Use clearly labelled demo data", value=price_file is None)

def demo_prices():
    rng = np.random.default_rng(17)
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=180)
    close = 24500 + np.cumsum(rng.normal(5, 115, len(dates)))
    open_ = np.r_[close[0], close[:-1]] + rng.normal(0, 35, len(dates))
    high = np.maximum(open_, close) + rng.uniform(15, 95, len(dates))
    low = np.minimum(open_, close) - rng.uniform(15, 95, len(dates))
    vol = rng.integers(100000, 900000, len(dates))
    return pd.DataFrame({"Date": dates, "Open": open_, "High": high, "Low": low, "Close": close, "Volume": vol})

def normalize_prices(df):
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    aliases = {"date":"date", "datetime":"date", "timestamp":"date",
               "open":"open", "high":"high", "low":"low", "close":"close",
               "adj_close":"close", "volume":"volume"}
    rename = {c: aliases[c] for c in df.columns if c in aliases}
    df = df.rename(columns=rename)
    required = ["date", "open", "high", "low", "close"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for c in ["open","high","low","close","volume"]:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=required).sort_values("date").drop_duplicates("date")
    if len(df) < 2:
        raise ValueError("Upload at least two valid price rows.")
    return df

def add_indicators(df):
    d = df.copy()
    d["SMA20"] = d["close"].rolling(20).mean()
    d["SMA50"] = d["close"].rolling(50).mean()
    delta = d["close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    d["RSI14"] = 100 - (100 / (1 + rs))
    prev_close = d["close"].shift(1)
    tr = pd.concat([(d["high"]-d["low"]), (d["high"]-prev_close).abs(),
                    (d["low"]-prev_close).abs()], axis=1).max(axis=1)
    d["ATR14"] = tr.rolling(14).mean()
    return d

def money(x):
    return f"{x:,.2f}"

st.subheader(f"{market} | Market overview")
if price_file is not None:
    try:
        prices = normalize_prices(pd.read_csv(price_file))
        data_label = "USER UPLOAD"
    except Exception as e:
        st.error(f"Price CSV error: {e}")
        prices = demo_prices()
        data_label = "DEMO FALLBACK"
elif use_demo:
    prices = demo_prices()
    data_label = "DEMO DATA — NOT LIVE"
else:
    prices = None
    data_label = "NO DATA"

if prices is None:
    st.warning("Upload a historical OHLCV CSV or enable demo data to view analysis.")
else:
    prices = add_indicators(prices)
    last = prices.iloc[-1]
    previous = prices.iloc[-2]
    change = last["close"] - previous["close"]
    pct = (change / previous["close"] * 100) if previous["close"] else 0
    st.caption(f"Source: {data_label} | Last row date: {pd.to_datetime(last['date']).date()} | Generated: {datetime.now().strftime('%d %b %Y, %H:%M:%S')}")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Latest close", money(last["close"]), f"{change:+,.2f} ({pct:+.2f}%)")
    c2.metric("RSI (14)", "—" if pd.isna(last["RSI14"]) else f"{last['RSI14']:.1f}")
    c3.metric("SMA 20", "—" if pd.isna(last["SMA20"]) else money(last["SMA20"]))
    c4.metric("ATR (14)", "—" if pd.isna(last["ATR14"]) else money(last["ATR14"]))

    tab1,tab2,tab3,tab4 = st.tabs(["Price & levels", "Options OI", "News & global", "Data guide"])
    with tab1:
        fig = go.Figure()
        fig.add_trace(go.Candlestick(x=prices["date"], open=prices["open"], high=prices["high"],
                                     low=prices["low"], close=prices["close"], name="Price"))
        fig.add_trace(go.Scatter(x=prices["date"], y=prices["SMA20"], name="SMA 20"))
        fig.add_trace(go.Scatter(x=prices["date"], y=prices["SMA50"], name="SMA 50"))
        fig.update_layout(height=480, xaxis_rangeslider_visible=False, margin=dict(l=10,r=10,t=25,b=10))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("#### Reference levels (from uploaded/demo history)")
        lookback = st.selectbox("Historical lookback", [20, 50, 100, 180], index=1)
        sample = prices.tail(min(lookback, len(prices)))
        a,b,c = st.columns(3)
        a.metric(f"{len(sample)}-row high", money(sample["high"].max()))
        b.metric(f"{len(sample)}-row low", money(sample["low"].min()))
        c.metric("Latest close", money(last["close"]))
        st.caption("These are simple lookback extremes, not guaranteed support/resistance or trade signals.")
        st.markdown("#### Recent price data")
        st.dataframe(prices.tail(15).sort_values("date", ascending=False), use_container_width=True)
        st.download_button("Download analysed price data", prices.to_csv(index=False), "vj_price_analysis.csv", "text/csv")
    with tab2:
        st.markdown("#### Options-chain OI calculator")
        if option_file is None:
            st.info("Upload an options CSV in the sidebar. No live option-chain data is connected.")
        else:
            try:
                opt = pd.read_csv(option_file)
                opt.columns = [str(c).strip().lower().replace(" ", "_") for c in opt.columns]
                required = ["strike","call_oi","put_oi"]
                miss = [x for x in required if x not in opt.columns]
                if miss:
                    st.error("Missing options columns: " + ", ".join(miss))
                else:
                    for col in ["strike","call_oi","put_oi","call_oi_change","put_oi_change","call_volume","put_volume","call_iv","put_iv"]:
                        if col in opt.columns:
                            opt[col] = pd.to_numeric(opt[col], errors="coerce")
                    call_total = opt["call_oi"].sum()
                    put_total = opt["put_oi"].sum()
                    pcr = put_total/call_total if call_total else np.nan
                    x,y,z = st.columns(3)
                    x.metric("Total Call OI", f"{call_total:,.0f}")
                    y.metric("Total Put OI", f"{put_total:,.0f}")
                    z.metric("PCR (Put OI / Call OI)", "—" if pd.isna(pcr) else f"{pcr:.3f}")
                    if {"call_oi_change","put_oi_change"}.issubset(opt.columns):
                        st.write("Change in OI totals")
                        x,y = st.columns(2)
                        x.metric("Call OI change", f"{opt['call_oi_change'].sum():+,.0f}")
                        y.metric("Put OI change", f"{opt['put_oi_change'].sum():+,.0f}")
                    fig2 = go.Figure()
                    fig2.add_bar(x=opt["strike"], y=opt["call_oi"], name="Call OI")
                    fig2.add_bar(x=opt["strike"], y=opt["put_oi"], name="Put OI")
                    fig2.update_layout(barmode="group", height=380, xaxis_title="Strike", yaxis_title="Open interest")
                    st.plotly_chart(fig2, use_container_width=True)
                    st.dataframe(opt.sort_values("strike"), use_container_width=True)
                    st.caption("PCR is descriptive, not a standalone bullish/bearish signal. Check timestamp, expiry, underlying and OI units.")
            except Exception as e:
                st.error(f"Options CSV error: {e}")
    with tab3:
        st.markdown("#### News monitor")
        st.warning("Live news ingestion is not connected in this first build. Use the source links below and verify event time and original publication.")
        st.markdown("- [RBI press releases](https://www.rbi.org.in/)")
        st.markdown("- [SEBI updates](https://www.sebi.gov.in/)")
        st.markdown("- [NSE market data](https://www.nseindia.com/)")
        st.markdown("- [BSE market data](https://www.bseindia.com/)")
        st.markdown("#### Global market watchlist")
        st.dataframe(pd.DataFrame({
            "Market": ["US S&P 500","US Nasdaq","Dow Jones","Japan Nikkei","Hong Kong Hang Seng","Germany DAX","UK FTSE","GIFT Nifty"],
            "What to check": ["Index move, futures and yields","Technology risk sentiment","Broad US equity tone","Asia session direction","China/HK risk sentiment","European risk tone","European risk tone","Indicative India pre-open cue"],
            "Live status": ["Not connected"]*8
        }), use_container_width=True, hide_index=True)
        st.caption("Market opening times change with daylight-saving time and holidays. Add a timezone-aware calendar in a later version.")
    with tab4:
        st.markdown("#### CSV formats")
        st.write("**Historical prices:** one row per candle/session. Required columns: Date, Open, High, Low, Close. Optional: Volume.")
        st.code("Date,Open,High,Low,Close,Volume\n2026-11-30,25000,25100,24920,25080,123456")
        st.write("**Options chain:** one row per strike for one underlying and one expiry. Required: Strike, Call_OI, Put_OI.")
        st.code("Strike,Call_OI,Put_OI,Call_OI_Change,Put_OI_Change\n25000,120000,185000,5000,12000")
        st.warning("Do not mix expiries, underlyings or timestamps in one options CSV. Confirm exchange data-use permissions before automating downloads.")

st.markdown("---")
st.caption("VJ Trading Intelligence is a research tool, not investment advice. Demo data is synthetic. This version does not provide live prices, verified trade calls or order execution.")
