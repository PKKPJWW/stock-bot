import os
import yfinance as yf
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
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

# قاموس أسماء أشهر الأسهم السعودية بالعربي
SAUDI_NAMES = {
    "2222.SR": "أرامكو السعودية",
    "1120.SR": "مصرف الراجحي",
    "1180.SR": "البنك الأهلي السعودي",
    "1010.SR": "بنك الرياض",
    "1150.SR": "مصرف الإنماء",
    "1140.SR": "بنك البلاد",
    "1020.SR": "بنك الجزيرة",
    "1060.SR": "البنك السعودي الأول",
    "1080.SR": "البنك العربي الوطني",
    "1030.SR": "البنك السعودي للاستثمار",
    "2010.SR": "سابك",
    "2020.SR": "سابك للمغذيات الزراعية",
    "1211.SR": "معادن",
    "7010.SR": "stc",
    "7020.SR": "موبايلي",
    "7030.SR": "زين السعودية",
    "2082.SR": "أكوا باور",
    "4013.SR": "سليمان الحبيب",
    "4003.SR": "إكسترا",
    "4200.SR": "الدريس",
    "2380.SR": "بترورابغ",
    "2280.SR": "المراعي",
    "4190.SR": "جرير",
    "4260.SR": "بدجت السعودية",
    "4030.SR": "البحري",
    "5110.SR": "كهرباء السعودية",
    "2350.SR": "كيان السعودية",
    "2310.SR": "سبكيم العالمية",
    "4300.SR": "دار الأركان",
}

# أسماء مختصرة للبحث السريع
SAUDI_ALIASES = {
    "أرامكو": "2222.SR",
    "ارامكو": "2222.SR",
    "الراجحي": "1120.SR",
    "الأهلي": "1180.SR",
    "الاهلي": "1180.SR",
    "الرياض": "1010.SR",
    "الإنماء": "1150.SR",
    "الانماء": "1150.SR",
    "البلاد": "1140.SR",
    "الجزيرة": "1020.SR",
    "الأول": "1060.SR",
    "العربي": "1080.SR",
    "سابك": "2010.SR",
    "معادن": "1211.SR",
    "الاتصالات": "7010.SR",
    "اس تي سي": "7010.SR",
    "موبايلي": "7020.SR",
    "زين": "7030.SR",
    "أكوا باور": "2082.SR",
    "اكوا باور": "2082.SR",
    "الحبيب": "4013.SR",
    "إكسترا": "4003.SR",
    "اكسترا": "4003.SR",
    "الدريس": "4200.SR",
    "المراعي": "2280.SR",
    "جرير": "4190.SR",
    "الكهرباء": "5110.SR",
    "كيان": "2350.SR",
    "سبكيم": "2310.SR",
    "دار الأركان": "4300.SR",
}

ARABIC_TO_SYMBOL = {name: sym for sym, name in SAUDI_NAMES.items()}
ARABIC_TO_SYMBOL.update(SAUDI_ALIASES)


def normalize_symbol(raw: str) -> str:
    """تحويل الاسم العربي أو الرقم السعودي أو الرمز الأمريكي إلى صيغة yfinance"""
    cleaned = raw.strip()

    # مطابقة مباشرة للاسم العربي الكامل أو المختصر
    if cleaned in ARABIC_TO_SYMBOL:
        return ARABIC_TO_SYMBOL[cleaned]

    # بحث جزئي إذا كتب جزء من الاسم العربي
    for name, sym in ARABIC_TO_SYMBOL.items():
        if cleaned in name:
            return sym

    sym = cleaned.upper()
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
            return f"❌ ما لقيت بيانات للسهم `{symbol}`. تأكد من الرمز أو الرقم."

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
        "اكتب **اسم السهم بالعربي** (مثال: `الراجحي` أو `الرياض`) أو **رقمه** (`2222`) أو **الرمز الأمريكي** (`AAPL`) وبتطلع لك الأزرار مباشرة.",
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
    sym = normalize_symbol(" ".join(context.args))
    await update.message.reply_text(fetch_price_text(sym), parse_mode="Markdown")


async def analyze_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("اكتب رمز السهم، مثال:\n`/analyze AAPL` أو اكتب `AAPL` مباشرة.", parse_mode="Markdown")
        return
    sym = normalize_symbol(" ".join(context.args))
    await update.message.reply_text(fetch_analyze_text(sym), parse_mode="Markdown")


async def forecast_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args:
        sym = normalize_symbol(" ".join(context.args))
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
    await update.message.reply_text("اختر السهم لعرض التوقع أو اكتب رمزه/اسمه مباشرة:", reply_markup=keyboard)


# --- استقبال رمز أو اسم السهم مباشرة بدون أمر ---
async def handle_symbol_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if text.startswith("/") or len(text) > 30:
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


def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN غير موجود في Variables على Railway!")

    app = ApplicationBuilder().token(BOT_TOKEN).build()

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