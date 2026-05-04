"""Telegram bot for Elvira's content assistant.
Simple first version with /start and /generate commands.
"""

import logging
import os
import random
from typing import Dict, List

from dotenv import load_dotenv
from openai import OpenAI
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

# Load variables from .env file
load_dotenv()

# Logging helps understand what happens when bot runs
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# Allowed topics for first version
TOPICS = [
    "косметология",
    "массаж тела",
    "уход за кожей",
    "антицеллюлитный массаж",
    "лимфодренаж",
    "расслабление",
    "запись на процедуру",
]


# OpenAI client from new Python SDK
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def build_prompt(topic: str) -> str:
    """Create prompt for one short social media post."""
    return f"""
Напиши короткий пост для соцсетей на тему: {topic}.

Требования:
- Язык: русский.
- Стиль: экспертно, тепло, человечно.
- Без медицинских обещаний и гарантий результата.
- Без агрессивных продаж.
- Длина: 600–900 символов.
- В конце мягкий призыв записаться на процедуру.
""".strip()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /start command."""
    await update.message.reply_text("Бот Эльвиры запущен")




async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send user chat_id."""
    if update.effective_chat is None or update.message is None:
        return

    await update.message.reply_text(f"Ваш chat_id: {update.effective_chat.id}")


async def generate(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Generate 3 post variants with approval buttons."""
    if update.message is None:
        return

    await update.message.reply_text("Генерирую 3 варианта поста... ⏳")

    variants: List[str] = []

    for _ in range(3):
        topic = random.choice(TOPICS)
        prompt = build_prompt(topic)

        response = client.responses.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
            input=prompt,
            temperature=0.9,
        )
        text = response.output_text.strip()
        variants.append(text)

    # Save generated variants in user_data to access after button click
    context.user_data["variants"] = variants

    # Build inline keyboard with 3 approval buttons
    keyboard = [
        [InlineKeyboardButton("Утвердить вариант 1", callback_data="approve_0")],
        [InlineKeyboardButton("Утвердить вариант 2", callback_data="approve_1")],
        [InlineKeyboardButton("Утвердить вариант 3", callback_data="approve_2")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    # Send each variant as separate message
    for idx, post in enumerate(variants, start=1):
        await update.message.reply_text(f"Вариант {idx}:\n\n{post}")

    await update.message.reply_text("Выберите подходящий вариант:", reply_markup=reply_markup)


async def approve_variant(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle inline button click and show approved post."""
    query = update.callback_query
    if query is None:
        return

    await query.answer()

    variants: List[str] = context.user_data.get("variants", [])
    try:
        selected_index = int(query.data.split("_")[1])
    except (IndexError, ValueError, AttributeError):
        await query.message.reply_text("Не удалось определить выбранный вариант.")
        return

    if selected_index < 0 or selected_index >= len(variants):
        await query.message.reply_text("Вариант не найден. Сгенерируйте посты снова через /generate.")
        return

    selected_text = variants[selected_index]
    await query.message.reply_text(f"Пост утверждён\n\n{selected_text}")


def main() -> None:
    """Start bot."""
    telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not telegram_token:
        raise ValueError("TELEGRAM_BOT_TOKEN не найден. Добавьте его в .env")

    application = Application.builder().token(telegram_token).build()

    # Register command handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("generate", generate))
    application.add_handler(CommandHandler("myid", myid))
    application.add_handler(CallbackQueryHandler(approve_variant, pattern=r"^approve_"))

    logger.info("Bot started")
    application.run_polling()


if __name__ == "__main__":
    main()
