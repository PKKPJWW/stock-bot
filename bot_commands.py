import os
import time
import requests
import yfinance as yf

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API_URL = "https://api.telegram.org/bot" + BOT_TOKEN


def send_message(chat_id, text):
    if not BOT_TOKEN:
        print("BOT_TOKEN is missing", flush=True)
        return
    try:
        requests.post(
            API_URL + "/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "HTML",
            },
            timeout=15,
        )
    except Exception as e:
        print("sendMessage error:", e, flush=True)


def get_price(symbol):
    symbol = symbol.upper().strip()
    if not symbol:
        return "اكتب رمز السهم، مثال:\n/price AAPL"
    try:
        hist = yf.Ticker(symbol).history(period="5d")
        if hist is None or hist.empty:
            return "تعذر العثور على بيانات للسهم: <b>" + symbol + "</b>"
        close = hist["Close"].dropna()
        if close.empty:
            return "لا توجد أسعار إغلاق متاحة لـ: <b>" + symbol + "</b>"

        last_close = float(close.iloc[-1])
        prev_close = float(close.iloc[-2]) if len(close) >= 2 else last_close
        change = last_close - prev_close
        pct = (change / prev_close * 100.0) if prev_close else 0.0
        arrow = "🟢" if change >= 0 else "🔴"
        sign = "+" if change >= 0 else ""

        line1 = arrow + " <b>" + symbol + "</b>"
        line2 = "السعر: <b>{:.2f}</b>".format(last_close)
        line3 = "التغير: <b>{}{:.2f} ({}{:.2f}%)</b>".format(sign, change, sign, pct)
        return line1 + "\n" + line2 + "\n" + line3
    except Exception as e:
        return "حدث خطأ أثناء جلب سعر " + symbol + ": " + str(e)


def analyze_stock(symbol):
    symbol = symbol.upper().strip()
    if not symbol:
        return "اكتب رمز السهم، مثال:\n/analyze AAPL"
    try:
        hist = yf.Ticker(symbol).history(period="3mo")
        if hist is None or hist.empty or len(hist) < 20:
            return "بيانات غير كافية لتحليل: <b>" + symbol + "</b>"

        close = hist["Close"].dropna()
        last_price = float(close.iloc[-1])
        sma20 = float(close.tail(20).mean())
        sma50 = float(close.tail(50).mean()) if len(close) >= 50 else last_price
        high_3m = float(close.max())
        low_3m = float(close.min())
        trend = "صاعد" if last_price > sma20 else "هابط"

        lines = [
            "تحليل سريع: <b>" + symbol + "</b>",
            "السعر الحالي: <b>{:.2f}</b>".format(last_price),
            "المتوسط (20 يوم): <b>{:.2f}</b>".format(sma20),
            "المتوسط (50 يوم): <b>{:.2f}</b>".format(sma50),
            "أعلى (3 أشهر): <b>{:.2f}</b>".format(high_3m),
            "أدنى (3 أشهر): <b>{:.2f}</b>".format(low_3m),
            "الاتجاه قصير المدى: <b>" + trend + "</b>",
        ]
        return "\n".join(lines)
    except Exception as e:
        return "حدث خطأ أثناء تحليل " + symbol + ": " + str(e)


def market_overview():
    indices = [
        ("تاسي", "^TASI"),
        ("إس آند بي 500", "^GSPC"),
        ("ناسداك", "^IXIC"),
    ]
    lines = ["<b>نظرة سريعة على السوق</b>"]
    for name, sym in indices:
        try:
            hist = yf.Ticker(sym).history(period="5d")
            if hist is None or hist.empty:
                lines.append("• " + name + ": غير متاح")
                continue
            close = hist["Close"].dropna()
            if len(close) >= 2:
                curr = float(close.iloc[-1])
                prev = float(close.iloc[-2])
                pct = ((curr - prev) / prev) * 100.0 if prev else 0.0
                icon = "🟢" if pct >= 0 else "🔴"
                sign = "+" if pct >= 0 else ""
                row = "{} {}: <b>{:.2f}</b> ({}{:.2f}%)".format(icon, name, curr, sign, pct)
                lines.append(row)
            elif len(close) == 1:
                row = "• {}: <b>{:.2f}</b>".format(name, float(close.iloc[-1]))
                lines.append(row)
            else:
                lines.append("• " + name + ": غير متاح")
        except Exception:
            lines.append("• " + name + ": تعذر الجلب")
    return "\n".join(lines)


def handle_command(chat_id, text):
    parts = text.strip().split(None, 1)
    if not parts:
        return
    cmd = parts[0].split("@")[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if cmd == "/start" or cmd == "/help":
        msg = "\n".join([
            "أهلاً بك في منبه الأسهم:",
            "• /market — نظرة سريعة على السوق",
            "• /price AAPL — سعر السهم",
            "• /analyze AAPL — تحليل سريع",
            "• /find 1120.SR — بحث/تحقق من رمز",
        ])
        send_message(chat_id, msg)
    elif cmd == "/market":
        send_message(chat_id, market_overview())
    elif cmd == "/price":
        send_message(chat_id, get_price(arg))
    elif cmd == "/analyze":
        send_message(chat_id, analyze_stock(arg))
    elif cmd == "/find":
        send_message(chat_id, get_price(arg))


def poll_updates():
    if not BOT_TOKEN:
        print("ERROR: BOT_TOKEN is missing in environment variables.", flush=True)
        while True:
            time.sleep(60)

    print("Bot polling started...", flush=True)
    offset = None

    while True:
        try:
            params = {"timeout": 30}
            if offset is not None:
                params["offset"] = offset

            res = requests.get(API_URL + "/getUpdates", params=params, timeout=40)
            data = res.json()

            if not data.get("ok"):
                print("Telegram API error:", data, flush=True)
                time.sleep(5)
                continue

            results = data.get("result", [])
            for update in results:
                offset = update["update_id"] + 1
                msg = update.get("message") or update.get("edited_message")
                if not msg:
                    continue
                chat = msg.get("chat") or {}
                chat_id = chat.get("id")
                text = msg.get("text", "")
                if chat_id is not None and text.startswith("/"):
                    try:
                        handle_command(chat_id, text)
                    except Exception as cmd_err:
                        print("Command error:", cmd_err, flush=True)
        except Exception as e:
            print("Polling error:", e, flush=True)
            time.sleep(5)


if __name__ == "__main__":
    poll_updates()