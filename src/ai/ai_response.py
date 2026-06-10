from openai import AsyncOpenAI
from core.config import settings
from nicegui import ui


client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=settings.openrouter_api_key,
)


async def ai_reply(user_text: str) -> str:
    try:
        completion = await client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": user_text},
            ],
        )
        return completion.choices[0].message.content
    except Exception as exc:  # noqa: BLE001
        ui.notify(f"AI error: {exc}", type="negative")
        return "Sorry — I couldn't generate a response."


async def ai_title(user_text: str) -> str:
    try:
        completion = await client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "Generate a 3-5 word title for a chat that starts "
                    "with this message. Reply with the title only, no quotes.",
                },
                {"role": "user", "content": user_text},
            ],
        )
        return completion.choices[0].message.content.strip().strip('"')
    except Exception:  # noqa: BLE001
        return user_text[:40]
