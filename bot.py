import logging
import asyncio
import os
from dotenv import load_dotenv
from openai import OpenAI
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# Загружаем переменные из .env файла
load_dotenv()

# Получаем ключи из переменных окружения
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

# Проверяем, что ключи загружены
if not GROQ_API_KEY or not TELEGRAM_TOKEN:
    raise ValueError("❌ Не найдены ключи в .env файле! Проверьте наличие GROQ_API_KEY и TELEGRAM_TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

openai_client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)

def load_faq(path: str = "faq.txt") -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "FAQ не найден."

FAQ_CONTENT = load_faq()

SYSTEM_PROMPT = f"""Ты — вежливый помощник, который отвечает на вопросы клиентов строго на основе FAQ.

FAQ:
{FAQ_CONTENT}

Правила:
- Отвечай только на основе FAQ выше
- Если ответа нет в FAQ — скажи: "К сожалению, у меня нет информации по этому вопросу. Обратитесь к менеджеру."
- Отвечай кратко и по делу
- Всегда отвечай на том же языке, на котором задан вопрос
"""

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Я бот-помощник. Задайте мне любой вопрос — я отвечу на основе нашего FAQ."
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Просто напишите свой вопрос!\nКоманды:\n/start — приветствие\n/help — помощь")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_question = update.message.text
    await update.message.chat.send_action("typing")
    try:
        response = openai_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_question}
            ],
            max_tokens=500,
            temperature=0.3
        )
        answer = response.choices[0].message.content
    except Exception as e:
        logging.error(f"OpenAI error: {e}")
        answer = "⚠️ Произошла ошибка. Попробуйте позже."
    await update.message.reply_text(answer)

async def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("✅ Бот запущен!")
    print(f"🤖 Используется Groq API ключ: {GROQ_API_KEY[:10]}...")

    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    # Держим бота живым до Ctrl+C
    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()

if __name__ == "__main__":
    asyncio.run(main())