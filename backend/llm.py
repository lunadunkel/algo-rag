import os
from mistralai.client import Mistral

# стили объяснения — выбираются на онбординге
STYLE_INSTRUCTIONS = {
    "beginner": (
        "объясняй очень просто, как школьнику. "
        "используй бытовые аналогии. избегай сложных терминов. "
        "пиши короткими предложениями."
    ),
    "normal": (
        "объясняй понятно, без излишних упрощений. "
        "хороший баланс теории и примеров на python."
    ),
    "technical": (
        "объясняй технически точно. используй правильные термины. "
        "приводи примеры кода на python. "
        "можно ссылаться на сложность алгоритмов (o-нотация)."
    ),
}


def build_prompt(user_question, task_context, known_topics, learning_style, rag_chunks):
    style = STYLE_INSTRUCTIONS.get(learning_style, STYLE_INSTRUCTIONS["normal"])

    # что пользователь уже знает
    known = ", ".join(known_topics) if known_topics else "ничего из стандартных тем"

    # берём топ-3 чанка из базы знаний
    rag_text = "\n\n".join(
        f"[пример — {c.get('title', '?')}, {c.get('difficulty', '?')}]\n{c.get('text', '')}"
        for c in rag_chunks[:3]
    )

    prompt = f"""ты — ai-помощник платформы algorag, помогающей изучать алгоритмы и структуры данных.

стиль объяснения: {style}

пользователь уже знает: {known}

контекст текущей задачи:
{task_context or 'не указан'}

релевантные примеры из базы знаний:
{rag_text or 'нет подходящих примеров'}

вопрос пользователя: {user_question}

ответь на вопрос лаконично. учти что пользователь уже знает перечисленные темы — не объясняй их с нуля. адаптируй ответ под выбранный стиль."""

    return prompt


def get_ai_response(user_question, task_context, known_topics, learning_style, rag_chunks):
    api_key = os.getenv("MISTRAL_API_KEY")
    if not api_key:
        print("ошибка: mistral api key не задан")
        raise RuntimeError("MISTRAL_API_KEY not set")

    client = Mistral(api_key=api_key)
    prompt = build_prompt(user_question, task_context, known_topics, learning_style, rag_chunks)

    print(f"отправляю запрос в mistral: {user_question[:50]}...")

    response = client.chat.complete(
        model=os.getenv("MISTRAL_MODEL", "mistral-small-latest"),
        messages=[{"role": "user", "content": prompt}],
    )

    answer = response.choices[0].message.content
    print(f"получен ответ, длина: {len(answer)} символов")
    return answer
