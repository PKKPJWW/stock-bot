import os
import time
import requests
import yfinance as yf

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"


def send_message(chat_id, text):
    try:
        requests.post(
            f"{API_URL}/sendMessage",
            json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
            timeout=15,
        )
    except Exception as e:
        print(f"sendMessage error: {e}")


def get_price(symbol):
    symbol = symbol.upper().strip()
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="5d")
        if hist.empty:
            return f"لم يتم العثور على بيانات للسهم: <b>{symbol}</b>"
        last_close = hist["Close"].iloc[-1]
        prev_close = hist["Close"].iloc[-2] if len(hist) > 1 else last_close
        change = last_close - prev_close
        pct = (change / prev_close * 100) if prev_close else 0
        arrow = "🟢" if change >= 0 else "🔴"
        return (
            f"{arrow} <b>{symbol}</b>\n"
            f"السعر: <b>{last_close:.2f}</b>\n"
            f"التغير: <b>{change:+.2f} ({pct:+.2f}%)</b>"
        )
    except Exception as e:
        return f"حدث خطأ أثناء جلب {symbol}: {e}"


def get_market():
    indices = {
        "^GSPC": "S&P 500",
        "^IXIC": "NASDAQ",
        "^DJI": "Dow Jones",
        "^TASI.SR": "تاسي (TASI)",
    }
    lines = ["<b>ملخص السوق:</b>"]
    for sym, name in indices.items():
        try:
            hist = yf.Ticker(sym).history(period="5d")
            if not hist.empty:
                last_c = hist["Close"].iloc[-1]
                prev_c = hist["Close"].iloc[-2] if len(hist) > 1 else last_c
                pct = ((last_c - prev_c) / prev_c * 100) if prev_c else 0
                arrow = "🟢" if pct >= 0 else "🔴"
                lines.append(f"{arrow} <b>{name}</b>: {last_c:,.2f} ({pct:+.2f}%)")
        except Exception:
            lines.append(f"⚪ <b>{name}</b>: غير متاح حالياً")
    return "\n".join(lines)


def find_stock(query):
    try:
        search = yf.Search(query, max_results=5)
        quotes = getattr(search, "quotes", []) or []
        if not quotes:
            return f"لا توجد نتائج لـ: <b>{query}</b>"
        lines = [f"<b>نتائج البحث عن: {query}</b>"]
        for q in quotes[:5]:
            sym = q.get("symbol", "")
            name = q.get("shortname") or q.get("longname") or ""
            exch = q.get("exchange", "")
            lines.append(f"• <b>{sym}</b> — {name} ({exch})")
        return "\n".join(lines)
    except Exception as e:
        return f"خطأ في البحث: {e}"


def analyze_stock(symbol):
    symbol = symbol.upper().strip()
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="3mo")
        if hist.empty or len(hist) < 20:
            return f"بيانات غير كافية لتحليل <b>{symbol}</b>"
        close = hist["Close"]
        last_price = close.iloc[-1]
        sma20 = close.tail(20).mean()
        sma50 = close.tail(50).mean() if len(close) >= 50 else close.mean()
        high_3m = close.max()
        low_3m = close.min()
        trend = "صاعد" if last_price > sma20 else "هابط"
        return (
            f"<b>تحليل سريع: {symbol}</b>\n"
            f"السعر الحالي: <b>{last_price:.2f}</b>\n"
            f"المتوسط (20 يوم): {sma20:.2f}\n"
            f"المتوسط (50 يوم): {sma50:.2f}\n"
            f"أعلى (3 أشهر): {high_3m:.2f}\n"
            f"أدنى (3 أشهر): {low_3m:.2f}\n"
            f"الاتجاه قصير المدى: <b>{trend}</b>"
        )
    except Exception as e:
        return f"حدث خطأ أثناء تحليل {symbol}: {e}"


def handle_command(chat_id, text):
    parts = text.strip().split(maxsplit=1)
    cmd = parts[0].split("@")[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd in ("/start", "/help"):
        send