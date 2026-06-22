import html
import logging
import requests
from typing import List

from telegram import Update
from telegram.constants import ChatAction, ParseMode
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from app.config import BACKEND_ASK_URL, TELEGRAM_BOT_TOKEN

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

LAST_SOURCES: dict[int, List[dict]] = {}

USER_LANG: dict[int, str] = {}


def split_text(text: str, max_len: int = 3500) -> List[str]:
    text = text.strip()
    if len(text) <= max_len:
        return [text]

    parts = []
    current = ""

    for paragraph in text.split("\n\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue

        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= max_len:
            current = candidate
        else:
            if current:
                parts.append(current)
            if len(paragraph) <= max_len:
                current = paragraph
            else:
                # fallback: ріжемо грубо
                for i in range(0, len(paragraph), max_len):
                    parts.append(paragraph[i:i + max_len])
                current = ""

    if current:
        parts.append(current)

    return parts


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return

    USER_LANG.setdefault(update.effective_user.id, "uk")

    text = (
        "Привіт. Я Telegram-бот для допомоги у вивченні Python.\n\n"
        "Я шукаю інформацію в документації Python і відповідаю на основі знайденого контексту.\n\n"
        "Доступні команди:\n"
        "/help — допомога\n"
        "/reset — очистити історію діалогу\n"
        "/lang uk — відповідати українською\n"
        "/lang en — відповідати англійською\n"
        "/sources — показати джерела останньої відповіді"
    )
    await update.message.reply_text(text)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return

    text = (
        "Напиши мені питання про Python, наприклад:\n"
        "• Як працюють класи в Python?\n"
        "• Що таке interactive mode?\n"
        "• Як працює range()?\n\n"
        "Я використаю документацію Python, знайду релевантні фрагменти і сформую відповідь."
    )
    await update.message.reply_text(text)


async def lang_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return

    if not context.args:
        await update.message.reply_text("Використання: /lang uk або /lang en")
        return

    lang = context.args[0].strip().lower()
    if lang not in {"uk", "en"}:
        await update.message.reply_text("Підтримуються лише: uk, en")
        return

    USER_LANG[update.effective_user.id] = lang
    await update.message.reply_text(f"Мову відповідей змінено на: {lang}")


async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return

    user = update.effective_user

    LAST_SOURCES.pop(user.id, None)

    await update.message.reply_text(
        "Локальний кеш останніх джерел очищено. "
        "Для повного очищення історії в БД бажано додати окремий backend endpoint /reset."
    )


async def sources_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return

    user_id = update.effective_user.id
    sources = LAST_SOURCES.get(user_id)

    if not sources:
        await update.message.reply_text("Ще немає джерел для показу.")
        return

    lines = ["Останні використані джерела:\n"]
    for i, src in enumerate(sources, start=1):
        title = src.get("title") or "Без назви"
        number = src.get("number") or "?"
        page_url = src.get("page_url") or ""
        lines.append(f"{i}. [{number}] {title}\n{page_url}")

    text = "\n\n".join(lines)
    for part in split_text(text):
        await update.message.reply_text(part)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return

    user = update.effective_user
    question = update.message.text.strip()

    if not question:
        await update.message.reply_text("Будь ласка, надішли текстове питання.")
        return

    selected_lang = USER_LANG.get(user.id, "uk")

    await update.message.chat.send_action(ChatAction.TYPING)

    payload = {
        "question": question,
        "top_k": 5,
        "language": selected_lang,
        "model_name": "gemma3:27b",
        "telegram_user_id": user.id,
        "telegram_username": user.username,
        "first_name": user.first_name,
    }

    try:
        response = requests.post(
            BACKEND_ASK_URL,
            json=payload,
            timeout=300,
        )
        response.raise_for_status()
        data = response.json()

        answer = data.get("answer", "Не вдалося сформувати відповідь.")
        contexts = data.get("contexts", [])
        LAST_SOURCES[user.id] = contexts

        for part in split_text(answer):
            await update.message.reply_text(part)

    except requests.HTTPError as e:
        logger.exception("HTTP error from backend")
        await update.message.reply_text(f"Помилка бекенда: {e}")
    except requests.RequestException as e:
        logger.exception("Request error")
        await update.message.reply_text(
            "Не вдалося звернутися до бекенда. Перевір, чи запущений FastAPI сервер."
        )
    except Exception as e:
        logger.exception("Unexpected bot error")
        await update.message.reply_text(f"Несподівана помилка: {e}")


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Telegram bot error", exc_info=context.error)


def main() -> None:
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("lang", lang_command))
    app.add_handler(CommandHandler("reset", reset_command))
    app.add_handler(CommandHandler("sources", sources_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    app.add_error_handler(error_handler)

    logger.info("Telegram bot started")
    app.run_polling()


if __name__ == "__main__":
    main()