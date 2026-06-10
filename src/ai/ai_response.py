
from openai import AsyncOpenAI
from core.config import settings
from nicegui import ui 

client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1", api_key=settings.openrouter_api_key
)


async def ai_title(input_data: str):
    try:
        # Forward the user's message to the OpenAI API
        completion = await client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "Generate a 3-5 word title for a chat that starts with this message. Reply with the title only, no quotes.",
                },
                {"role": "user", "content": input_data},
            ],
        )
        # Extract and return the AI's response
        return completion.choices[0].message.content.strip().strip('"')

    except Exception as e:
        # Properly handle potential API errors
        ui.notify(f"AI error: {e}", type="negative")
        return "Sorry — I couldn't generate a response."


async def ai_reply(input_data: str) -> str:
    """The main endpoint to handle chat interactions."""
    try:
        # Forward the user's message to the OpenAI API
        completion = await client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": input_data},
            ],
        )
        # Extract and return the AI's response
        return completion.choices[0].message.content

    except Exception as e:
        # Properly handle potential API errors
        ui.notify(f"AI error: {e}", type="negative")
        return "Sorry — I couldn't generate a response."
