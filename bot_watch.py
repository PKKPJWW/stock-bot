import json, os, time, requests, yfinance as yf
from datetime import datetime
from zoneinfo import ZoneInfo

BOT_TOKEN, CHAT_ID = os.environ["BOT_TOKEN"], os.environ["CHAT_ID"]
SEND_TEST_MSG, COOLDOWN_HOURS, STATE_FILE = False, 12, "alert_state.json"

STOCK_LOOKUP = {"أرامكو": "2222.SR", "aramco": "2222.SR", "الراجحي": "1120.SR", "سابك": "2010.SR", "الأهلي": "1180.SR", "stc": "7010.SR", "الاتصالات": "7010.SR", "آبل": "AAPL", "ابل": "AAPL", "apple": "AAPL", "مايكروسوفت": "MSFT", "microsoft": "MSFT", "نفيديا": "NVDA", "nvidia": "NVDA", "تسلا": "TSLA", "tesla": "TSLA"}

WATCHLIST = [
    {"name": "أرامكو", "symbol": "2222.SR", "target": 25.0, "direction": "below"},
    {"name": "الراجحي", "symbol": "1120.SR", "target": 75.0, "direction": "below"},
    {"name": "آبل", "symbol": "AAPL", "target": 260.0, "direction": "below"},
]

def load_state():
    if not os.path.exists(STATE_FILE): return {}
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) else {}
    except Exception: return {}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def resolve_symbol(item):
    if item.get("symbol"): return str(item["symbol"]).strip().upper()
    k = str(item.get("name", "")).strip().lower()
    return STOCK_LOOKUP.get(k, k.upper())

def market_status_line():
    r_now, n_now = datetime.now(ZoneInfo("Asia/Riyadh")), datetime.now(ZoneInfo("America/New_York"))
    sa = r_now.weekday() in (0, 1, 2, 3, 6) and (10, 0) <= (r_now.hour, r_now.minute) <= (15, 0)
    us = n_now.weekday() in (0, 1, 2, 3, 4) and (9, 30) <= (n_now.hour, n_now.minute) <= (16, 0)
    return f"السوق السعودي: {'مفتوح' if sa else 'مغلق'} | الأمريكي: {'مفتوح' if us else 'مغلق'}"

def compute_rsi(close, period=14):
    d = close.diff()
    g = d.clip(lower=0).rolling(period).mean()
    l = (-d.clip(upper=0)).rolling(period).mean()
    rsi = 100 - (100 / (1 + (g / l.replace(0, 1e-9))))
    return float(rsi.iloc[-1]) if not rsi.empty else 50.0

def send_telegram(text):
    requests.post(f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage", json={"chat_id": CHAT_ID, "text": text}, timeout=15).raise_for_status()

def should_send(state, key, price, cooldown_sec):
    e = state.get(key)
    if not e: return True
    elapsed = time.time() - float(e.get("last_sent_ts", 0))
    lp = e.get("last_price")
    moved = isinstance(lp, (int, float)) and lp > 0 and abs(price - lp) / lp >= 0.015
    return elapsed >= cooldown_sec or moved

def main():
    state, cooldown_sec = load_state(), COOLDOWN_HOURS * 3600
    if SEND_TEST_MSG: send_telegram(f"اختبار منبه الأسهم شغال.\n{market_status_line()}")
    for item in WATCHLIST:
        sym, name, target, direction = resolve_symbol(item), item.get("name", ""), float(item["target"]), item.get("direction", "below")
        hist = yf.Ticker(sym).history(period="1mo")
        if hist.empty: continue
        close = hist["Close"].dropna()
        if close.empty: continue
        price, rsi = float(close.iloc[-1]), compute_rsi(close)
        if not ((price <= target) if direction == "below" else (price >= target)): continue
        key = f"{sym}:{direction}:{target}"
        if not should_send(state, key, price, cooldown_sec): continue
        send_telegram(f"تنبيه سهم: {name or sym} ({sym})\nالسعر الحالي: {price:.2f}\nالهدف: {target:.2f}\nRSI(14): {rsi:.1f}\n{market_status_line()}")
        state[key] = {"last_sent_ts": time.time(), "last_price": round(price, 4), "symbol": sym}
    save_state(state)

if __name__ == "__main__": main()