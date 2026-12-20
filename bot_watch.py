import os
import requests
import yfinance as yf

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

WATCHLIST = [
    {"name": "أرامكو", "symbol": "2222.SR", "target": 28.00},
    {"name": "الراجحي", "symbol": "1120.SR", "target": 90.00},
    {"name": "آبل", "symbol": "AAPL", "target": 230.00},
]

def send_tg(msg: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg}, timeout=15)

def check_stock(item):
    symbol = item["symbol"]
    target = item["target"]
    name = item["name"]

    df = yf.download(symbol, period="1mo", interval="1h", progress=False)
    if df.empty or len(df) < 15:
        return

    close = df["Close"].squeeze()
    last_price = float(close.iloc[-1])

    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, 1e-9)
    rsi = float((100 - (100 / (1 + rs))).iloc[-1])

    if last_price >= target or rsi < 32:
        send_tg(
            f"تنبيه سهم: {name} ({symbol})\n"
            f"السعر الحالي: {last_price:.2f}\n"
            f"سعر الهدف: {target:.2f}\n"
            f"مؤشر RSI: {rsi:.1f}"
        )

if __name__ == "__main__":
    for stock in WATCHLIST:
        check_stock(stock)
