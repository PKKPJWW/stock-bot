import os
import yfinance as yf
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# التوكن يُقرأ تلقائياً من Railway Variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")

# قاموس أسماء أشهر الأسهم السعودية بالعربي (تقدر تضيف أي سهم جديد هنا)
SAUDI_NAMES = {
    "2222.SR": "أرامكو السعودية",
    "1120.SR": "مصرف الراجحي",
    "1180.SR": "البنك الأهلي السعودي",
    "2010.SR": "سابك",
    "7010.SR": "stc",
    "2020.SR": "سابك للمغذيات الزراعية",
    "1211.SR": "معادن",
    "4003.SR": "إكسترا",
    "2380.SR": "بترورابغ",
    "4200.SR": "الدريس",
    "4013.SR": "سليمان الحبيب",
    "2082.SR": "أكوا باور",
    "1150.SR": "مصرف الإنماء",
    "1140.SR": "بنك البلاد",
    "1010.SR": "بنك الرياض",
}


def normalize_symbol(raw: str) -> str:
    """تنظيف الرمز وإضافة .SR تلقائياً إذا كان رقم سهم سعودي"""
    sym = raw.strip().upper()
    if sym.isdigit():
        return f"{sym}.SR"
    return sym


def get_display_name(symbol: str, info: dict) -> str:
    """الأسهم السعودية بالعربي، والأمريكية بالإنجليزي"""
    if symbol.endswith(".SR"):
        return SAUDI_NAMES.get(symbol, info.get("shortName") or symbol)
    return info.get("shortName") or info.get("longName") or symbol


def fetch_price_text(symbol: str) -> str:
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="5d")
        if hist.empty:
            return f"❌ ما لقيت بيانات للسهم `{symbol}`. تأكد من الرمز."

        info = ticker.info or {}
        name = get_display_name(symbol, info)
        last_close = hist["Close"].iloc[-1]
        prev_close = hist["Close"].iloc[-2] if len(hist) >= 2 else last_close
        change = last_close - prev_close
        pct = (change / prev_close) * 100 if prev_close else 0
        emoji = "🟢" if change >= 0 else "🔴"
        currency = "SAR" if symbol.endswith(".SR") else "USD"

        return (
            f"{emoji} **{name}** (`{symbol}`)\n"
            f"السعر: **{last_close:.2f} {currency}**\n"
            f"التغير: {change:+.2f} ({pct:+.2f}%)"
        )
    except Exception:
        return f"❌ صار خطأ أثناء جلب سعر `{symbol}`."


def fetch_analyze_text(symbol: str) -> str:
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="6mo")
        if hist.empty or len(hist) < 20:
            return f"❌ البيانات غير كافية لتحليل `{symbol}`."

        info = ticker.info or {}
        name = get_display_name(symbol, info)
        close = hist["Close"]
        last = close.iloc[-1]
        sma20 = close.rolling(20).mean().iloc[-1]
        sma50 = close.rolling(50).mean().iloc[-1] if len(close) >= 50 else sma20
        high_6m = hist["High"].max()
        low_6m = hist["Low"].min()
        currency = "SAR" if symbol.endswith(".SR") else "USD"

        trend = "صاعد 🟢" if last > sma20 and sma20 >= sma50 else ("هابط 🔴" if last < sma20 and sma20 < sma50 else "عرضي 🟡")

        return (
            f"📊 **تحليل {name}** (`{symbol}`)\n"
            f"• السعر الحالي: {last:.2f} {currency}\n"
            f"• الاتجاه العام: **{trend}**\n"
            f"• متوسط 20 يوم: {sma20:.2f}\n"
            f"• متوسط 50 يوم: {sma50:.2f}\n"
            f"• أعلى سعر (6 أشهر): {high_6m:.2f}\n"
            f"• أقل سعر (6 أشهر): {low_6m:.2f}"
        )
    except Exception:
        return f"❌ صار خطأ أثناء تحليل `{symbol}`."


def fetch_forecast_text(symbol: str) -> str:
    """توقع إرشادي مبني على الزخم والمتوسطات المتحركة"""
    try:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="3mo")
        if hist.empty or len(hist) < 20:
            return f"❌ البيانات غير كافية لتوقع `{symbol}`."

        info = ticker.info or {}
        name = get_display_name(symbol, info)
        close = hist["Close"]
        last = close.iloc[-1]
        sma10 = close.rolling(10).mean().iloc[-1]
        sma30 = close.rolling(30).mean().iloc[-1] if len(close) >= 30 else sma10
        momentum = ((last - close.iloc[-10]) / close.iloc[-10]) * 100

        if last > sma10 > sma30 and momentum > 0:
            outlook = "إيجابي / ميل للصعود 📈"
        elif last < sma10 < sma30 and momentum < 0:
            outlook = "سلبي / ميل للهبوط 📉"
        else:
            outlook = "محايد / تذبذب عرضي ↔️"

        return (
            f"🔮 **توقع إرشادي لـ {name}** (`{symbol}`)\n"
            f"• النظرة الفنية: **{outlook}**\n"
            f"• زخم آخر 10 أيام: {momentum:+.2f}%\n"
            f"• السعر مقابل متوسط 10 أيام: {'أعلى' if last >= sma10 else 'أقل'}\n\n"
            f"_تنبيه: هذا تحليل فني إرشادي مبني على بيانات تاريخية وليس توصية استثمارية._"
        )
    except Exception:
        return f"❌ صار خطأ أثناء إعداد توقع `{symbol}`."


def action_keyboard(symbol: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("💰 السعر", callback_data=f"act:price:{symbol}"),
            InlineKeyboardButton("📊 التحليل", callback_data=f"act:analyze:{symbol}"),
        ],
        [
            InlineKeyboardButton("🔮 التوقع", callback_data=f"act:forecast:{symbol}"),
        ],
    ])


# --- الأوامر ---
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً بك في بوت الأسهم!\n\n"
        "أسهل طريقة للاستخدام:\n"
        "اكتب **رمز السهم فقط** (مثال: `AAPL` أو `2222` أو `2222.SR`) وبتطلع لك أزرار: السعر، التحليل، والتوقع.",
        parse_mode="Markdown",
    )


async def market_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    indices = [
        ("تاسي", "^TASI.SR"),
        ("إس آند بي 500", "^GSPC"),
        ("ناسداك", "^IXIC"),
    ]
    lines = ["**نظرة سريعة على السوق:**"]
    for label, sym in indices:
        try:
            hist = yf.Ticker(sym).history(period="5d")
            if hist.empty:
                lines.append(f"• {label}: غير متاح")
                continue
            last = hist["Close"].iloc[-1]
            prev = hist["Close"].iloc[-2] if len(hist) >= 2 else last
            pct = ((last - prev) / prev) * 100 if prev else 0
            emoji = "🟢" if pct >= 0 else "🔴"
            lines.append(f"{emoji} {label}: `{last:.2f}` ({pct:+.2f}%)")
        except Exception:
            lines.append(f"• {label}: غير متاح")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def price_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("اكتب رمز السهم، مثال:\n`/price AAPL` أو اكتب `AAPL` مباشرة.", parse_mode="Markdown")
        return
    sym = normalize_symbol(context.args[0])
    await update.message.reply_text(fetch_price_text(sym), parse_mode="Markdown")


async def analyze_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("اكتب رمز السهم، مثال:\n`/analyze AAPL` أو اكتب `AAPL` مباشرة.", parse_mode="Markdown")
        return
    sym = normalize_symbol(context.args[0])
    await update.message.reply_text(fetch_analyze_text(sym), parse_mode="Markdown")


async def forecast_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args:
        sym = normalize_symbol(context.args[0])
        await update.message.reply_text(fetch_forecast_text(sym), parse_mode="Markdown")
        return
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("AAPL", callback_data="act:forecast:AAPL"),
            InlineKeyboardButton("NVDA", callback_data="act:forecast:NVDA"),
        ],
        [
            InlineKeyboardButton("أرامكو (2222)", callback_data="act:forecast:2222.SR"),
            InlineKeyboardButton("الراجحي (1120)", callback_data="act:forecast:1120.SR"),
        ],
    ])
    await update.message.reply_text("اختر السهم لعرض التوقع أو اكتب رمزه مباشرة:", reply_markup=keyboard)


# --- استقبال رمز السهم مباشرة بدون أمر ---
async def handle_symbol_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if text.startswith("/") or " " in text or len(text) > 10:
        return

    symbol = normalize_symbol(text)
    await update.message.reply_text(
        f"اختر المطلوب للسهم **`{symbol}`**:",
        reply_markup=action_keyboard(symbol),
        parse_mode="Markdown",
    )


# --- التعامل مع الضغط على الأزرار ---
async def handle_action_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    _, action, symbol = query.data.split(":", 2)

    if action == "price":
        result = fetch_price_text(symbol)
    elif action == "analyze":
        result = fetch_analyze_text(symbol)
    elif action == "forecast":
        result = fetch_forecast_text(symbol)
    else:
        result = "خيار غير معروف."

    await query.edit_message_text(result, parse_mode="Markdown", reply_markup=action_keyboard(symbol))


async def post_init(app):
    await app.bot.set_my_commands([
        BotCommand("start", "بدء البوت"),
        BotCommand("market", "نظرة على السوق"),
        BotCommand("price", "سعر سهم"),
        BotCommand("analyze", "تحليل سهم"),
        BotCommand("forecast", "توقع لسهم"),
    ])


def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN غير موجود في Variables على Railway!")

    app = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()

    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("market", market_cmd))
    app.add_handler(CommandHandler("price", price_cmd))
    app.add_handler(CommandHandler("analyze", analyze_cmd))
    app.add_handler(CommandHandler("forecast", forecast_cmd))

    app.add_handler(CallbackQueryHandler(handle_action_button, pattern=r"^act:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_symbol_text))

    print("Bot polling started...")
    app.run_polling()


if __name__ == "__main__":
    main()