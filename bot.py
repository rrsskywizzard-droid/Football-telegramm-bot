import requests
import datetime
import pytz

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

# ================== НАСТРОЙКИ ==================

BOT_TOKEN = "7989387884:AAHZfibQeJk-8K9l0CJdZL-1RMeqyZ6Bdow"
FOOTBALL_API_KEY = "cd6540be8ccb7e73e3f6661f98caa1ec8c094054395d7c14893bc6ad35689c23"

API_URL = "https://api-football-v1.p.rapidapi.com/v3/fixtures"

HEADERS = {
    "X-RapidAPI-Key": FOOTBALL_API_KEY,
    "X-RapidAPI-Host": "api-football-v1.p.rapidapi.com"
}

TIMEZONE = pytz.timezone("Asia/Almaty")

# Топ-лиги (ID api-football)
LEAGUES = {
    "England": 39,
    "Spain": 140,
    "Italy": 135,
    "Germany": 78,
    "France": 61,
    "Netherlands": 88,
    "Portugal": 94,
    "Turkey": 203,
    "Belgium": 144,
    "Scotland": 179,
}

CACHE_TEXT = ""


# ================== ЛОГИКА ==================

def fetch_today_matches():
    global CACHE_TEXT

    now = datetime.datetime.now(TIMEZONE)
    start = now.replace(hour=10, minute=0, second=0)
    end = start + datetime.timedelta(days=1)

    text_lines = ["⚽ Матчи фаворитов (10:00 → 10:00)\n"]

    for league_name, league_id in LEAGUES.items():
        params = {
            "league": league_id,
            "from": start.strftime("%Y-%m-%d"),
            "to": end.strftime("%Y-%m-%d"),
            "season": now.year,
            "timezone": "Asia/Almaty",
        }

        try:
            r = requests.get(API_URL, headers=HEADERS, params=params, timeout=15)
            data = r.json()
        except Exception:
            continue

        if "response" not in data:
            continue

        for match in data["response"]:
            home = match["teams"]["home"]["name"]
            away = match["teams"]["away"]["name"]
            time = match["fixture"]["date"][11:16]

            text_lines.append(
                f"{league_name}\n"
                f"🏠 {home} vs {away}\n"
                f"⏰ {time}\n"
            )

    if len(text_lines) == 1:
        CACHE_TEXT = "❌ Матчей не найдено"
    else:
        CACHE_TEXT = "\n".join(text_lines)

    return CACHE_TEXT


# ================== TELEGRAM ==================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = ReplyKeyboardMarkup(
        [["⭐ Фавориты"]],
        resize_keyboard=True
    )

    await update.message.reply_text(
        "Бот запущен ✅\n"
        "Нажми ⭐ Фавориты или жди рассылку в 10:00",
        reply_markup=keyboard
    )

    schedule_daily(context.application, update.effective_chat.id)


async def favorites(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not CACHE_TEXT:
        fetch_today_matches()

    await update.message.reply_text(CACHE_TEXT)


async def daily_job(context: ContextTypes.DEFAULT_TYPE):
    chat_id = context.job.chat_id
    text = fetch_today_matches()
    await context.bot.send_message(chat_id=chat_id, text=text)


def schedule_daily(app: Application, chat_id: int):
    time_10 = datetime.time(hour=10, minute=0, tzinfo=TIMEZONE)

    app.job_queue.run_daily(
        daily_job,
        time=time_10,
        chat_id=chat_id,
        name=f"daily_{chat_id}"
    )


# ================== ЗАПУСК ==================

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("favorites", favorites))

    app.run_polling()


if __name__ == "__main__":
    main()