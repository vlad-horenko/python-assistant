from typing import Optional
import ollama

from app.config import OLLAMA_MODEL_NAME


SYSTEM_PROMPT = '''
Ти асистент, який дає рекомендації щодо вивчення мови програмування Python. Тобі надається контекст, і на основі цього контексту тобі потрібно дати відповідь на запитання користувача. Відповідати потрібно максимально коректно та без агресії. Якщо відповіді немає в контексті, потрібно відповісти максимально правильно та точно всеодно.
'''

def ask_ollama(
    prompt: str,
    model_name: Optional[str] = None,
    temperature: float = 0.2,
) -> str:
    selected_model = model_name or OLLAMA_MODEL_NAME

    response = ollama.chat(
        model=selected_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        options={"temperature": temperature},
    )

    return response["message"]["content"]