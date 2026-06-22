from typing import Any

from app.chat_history import add_message, get_last_messages, upsert_user
from app.llm_ollama import ask_ollama
from app.retriever import retrieve_contexts


def format_history(history: list[dict[str, str]]) -> str:
    if not history:
        return "Історія відсутня."

    lines = []
    for msg in history:
        role = "User" if msg["role"] == "user" else "Assistant"
        lines.append(f"{role}: {msg['content']}")
    return "\n".join(lines)


def build_rag_prompt(
    user_query: str,
    contexts: list[dict[str, Any]],
    history: list[dict[str, str]],
) -> str:
    history_block = format_history(history)

    if not contexts:
        return f"""
Ти AI-асистент для навчання Python.

Останні 5 повідомлень діалогу:
{history_block}

Поточний запит користувача:
{user_query}

У базі знань не знайдено достатнього контексту.
Чесно скажи про це, не вигадуй інформацію і попроси уточнення.
""".strip()

    context_blocks = []
    for i, ctx in enumerate(contexts, start=1):
        block = f"""
[Context {i}]
Section number: {ctx.get("number")}
Title: {ctx.get("title")}
URL: {ctx.get("page_url")}
Content:
{ctx.get("text")}
""".strip()
        context_blocks.append(block)

    joined_context = "\n\n".join(context_blocks)

    return f"""
Ти AI-асистент для допомоги у вивченні Python.

Правила:
1. Враховуй попередні повідомлення діалогу.
2. Пояснюй просто і зрозуміло.
3. Якщо доречно, додай короткий приклад коду.
4. В кінці коротко вкажи використані секції документації.
5. В відповіді не потрібно вказувати фрази по типу, на основі контексту і тд, відповідь потрібно надавати максимально природньо, щоб не виглядало що це AI.

Останні 5 повідомлень діалогу:
{history_block}

Поточний запит користувача:
{user_query}

Контекст:
{joined_context}

Сформуй відповідь українською мовою.
""".strip()


def answer_question(
    user_query: str,
    telegram_user_id: int,
    telegram_username: str | None = None,
    first_name: str | None = None,
    top_k: int = 5,
    language: str | None = "en",
    model_name: str | None = None,
) -> dict[str, Any]:
    upsert_user(
        telegram_user_id=telegram_user_id,
        telegram_username=telegram_username,
        first_name=first_name,
    )

    history = get_last_messages(telegram_user_id, limit=5)

    contexts = retrieve_contexts(
        query=user_query,
        top_k=top_k,
        language=language,
    )

    prompt = build_rag_prompt(
        user_query=user_query,
        contexts=contexts,
        history=history,
    )

    answer = ask_ollama(prompt, model_name=model_name)

    add_message(telegram_user_id, "user", user_query)
    add_message(telegram_user_id, "assistant", answer)

    return {
        "question": user_query,
        "answer": answer,
        "contexts": contexts,
    }