import os
import time
import requests
import yfinance as yf

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"


def send_message(chat_id, text):
    if not BOT_TOKEN:
        return
    try:
        requests.post(
            f"{API_URL}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
            },
            timeout=15,
        )
    except Exception as e:
        print(f"sendMessage error: {e}", flush=True)


def get_price(symbol):
    symbol = symbol.upper().strip()
    if not symbol:
        return "يرجى كتابة رمز السهم، مثال: /price AAPL"
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="5d")
        if hist.empty:
            return f"تعذر العثور على بيانات للسهم <b>{symbol}</b>"
        close = hist["Close"].dropna()
        if close.empty:
            return f"لا توجد أسعار إغلاق متاحة لـ <b>{symbol}</b>"

        last_close = float(close.iloc[-1])
        prev_close = float(close.iloc[-2]) if len(close) >= 2 else last_close
        change = last_close - prev_close
        pct = (change / prev_close * 100) if prev_close else 0.0
        arrow = "🟢" if change >= 0 else "🔴"
        sign = "+" if change >= 0 else ""

        return (
            f"{arrow} <b>{symbol}</b>\n"
            f"السعر: <b>{last_close:.2f}</b>\n"
            f"التغير: <b>{sign}{change:.2f} ({sign}{pct:.2f}%)</b>"
        )
    except Exception as e:
        return f"حدث خطأ أثناء جلب سعر {symbol}: {e}"


def analyze_stock(symbol):
    symbol = symbol.upper().strip()
    if not symbol:
        return "يرجى كتابة رمز السهم، مثال: /analyze AAPL"
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="3mo")
        if hist.empty or len(hist) < 20:
            return f"بيانات غير كافية لتحليل <b>{symbol}</b>"

        close = hist["Close"].dropna()
        last_price = float(close.iloc[-1])
        sma20 = float(close.tail(20).mean())
        sma50 = float(close.tail(50).mean()) if len(close) >= 50 else last_price
        high_3m = float(close.max())
        low_3m = float(close.min())
        trend = "صاعد" if last_price > sma20 else "هابط"

        return (
            f"تحليل سريع: <b>{symbol}</b>\n"
            f"السعر الحالي: <b>{last_price:.2f}</b>\n"
            f"المتوسط (20 يوم): <b>{sma20:.2f}</b>\n"
            f"المتوسط (50 يوم): <b>{sma50:.2f}</b>\n"
            f"أعلى (3 أشهر): <b>{high_3m:.2f}</b>\n"
            f"أدنى (3 أشهر): <b>{low_3m:.2f}</b>\n"
            f"الاتجاه قصير المدى: <b>{trend}</b>"