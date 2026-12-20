import json
import os
import time
import requests
import yfinance as yf

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]

SEND_TEST_MSG = False
COOLDOWN_HOURS = 12
STATE_FILE = "alert_state.json"

STOCK_LOOKUP = {
    "أرامكو": "2222.SR",
    "الراجحي": "1120.SR",
    "سابك": "2010.SR",
    "الأهلي": "1180.SR",
    "STC": "7010.SR",
    "آبل": "AAPL",
    "مايكروسوفت": "MSFT",
    "نفيديا": "NVDA",
    "تسلا": "TSLA",
}

WATCHLIST = [
    {"name": "أرامكو", "symbol": "2222.SR", "target": 30.0},
    {"name": "الراجحي", "symbol": "1120.SR", "target": 95.0},
    {"name": "آبل", "symbol": "AAPL", "target": 260.0},
]


def resolve_symbol(item: dict) -> str:
    if item.get("symbol"):
        return item["symbol"]
    return STOCK_LOOKUP.get(item["name"], item["name"])


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_state(state: dict):
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("STATE_SAVE_ERR:", e)


def send_tg(msg: str) -> bool:
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(
            url,
            json={"chat_id": CHAT_ID, "text": msg},
            timeout=15,
        )
        print("TG_STATUS:", r.status_code, r.text)
        return r.status_code == 200
    except Exception as e:
        print("TG_ERROR:", e)
        return False


def compute_rsi(close_series, period: int = 14) -> float:
    delta = close_series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, 1e-9)
    rsi = 100 - (100 / (1 + rs))
    return float(rsi.iloc[-1])


def check_stock(item: dict, state: dict):
    name = item["name"]
    symbol = resolve_symbol(item)
    target = float(item["target"])

    try:
        df = yf.download(symbol, period="1mo", interval="1d", progress=False)
        if df is None or df.empty or len(df) < 15:
            print(f"SKIP {symbol}: insufficient data")
            return

        close = df["Close"].squeeze()
        last_price = float(close.iloc[-1])
        rsi = compute_rsi(close)
        print(f"CHECK {symbol} ({name}): price={last_price:.2f}, target={target:.2f}, rsi={rsi:.1f}")

        triggered = last_price >= target or rsi <= 30 or rsi >= 70
        if not triggered:
            return

        now = time.time()
        last_sent = float(state.get(symbol, 0))
        if (now - last_sent) < COOLDOWN_HOURS * 3600:
            print(f"COOLDOWN {symbol}: skipped duplicate alert")
            return

        msg = (
            f"تنبيه سهم: {name} ({symbol})\n"
            f"السعر الحالي: {last_price:.2f}\n"
            f"الهدف: {target:.2f}\n"
            f"RSI(14): {rsi:.1f}"
        )
        if send_tg(msg):
            state[symbol] = now
    except Exception as e:
        print(f"ERR {symbol}: {e}")


def main():
    if SEND_TEST_MSG:
        send_tg("✅ اختبار منبه الأسهم من GitHub Actions — الاتصال شغال.")

    state = load_state()
    for item in WATCHLIST:
        check_stock(item, state)
    save_state(state)


if __name__ == "__main__":
    main()