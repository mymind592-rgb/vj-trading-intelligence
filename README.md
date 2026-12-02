# VJ Trading Intelligence — MVP v1.0

A mobile-friendly Streamlit dashboard for market research.

## Included
- Instrument selector for Nifty 50, Bank Nifty, Sensex, Fin Nifty, stocks and global indices
- Historical OHLCV CSV upload
- Candlestick chart, SMA20, SMA50, RSI14 and ATR14
- Historical lookback high/low levels
- Options-chain CSV upload with total Call OI, Put OI and PCR
- OI chart and data table
- News and global-market watchlist placeholders
- Explicit labels for demo / uploaded data

## Important limitations
- No live exchange feed is connected.
- Demo prices are synthetic and must never be used for trading.
- CSV ingestion is manual in this MVP.
- Confirm data-use permissions before automating exchange data downloads.
- No buy/sell signals or order execution.

## Deploy on Streamlit Community Cloud
1. Upload `app.py`, `requirements.txt`, and `README.md` to a GitHub repository.
2. Visit https://share.streamlit.io and sign in with GitHub.
3. Choose Create app.
4. Select your repository, branch `main`, and main file path `app.py`.
5. Deploy.

## CSV formats
Price CSV columns: `Date, Open, High, Low, Close` (Volume optional).

Options CSV columns: `Strike, Call_OI, Put_OI` (optional: `Call_OI_Change, Put_OI_Change, Call_Volume, Put_Volume, Call_IV, Put_IV`).

Use one underlying, one expiry and one timestamp per options file.
