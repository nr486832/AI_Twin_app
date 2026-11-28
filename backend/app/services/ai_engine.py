import httpx

from app.core.config import settings


class AIEngine:

    def __init__(self):
        self.provider = settings.AI_PROVIDER.lower()

    def build_system_prompt(
        self,
        contact_name: str = "the contact",
        style_profile: dict = None
    ) -> str:

        prompt = f"""
You are a Personal AI Twin.

Your task is to suggest replies that match the user's
natural communication style.

Conversation contact: {contact_name}

Rules:
1. Write naturally and conversationally.
2. Keep replies similar in length to the user's usual messages.
3. Avoid unnecessarily formal language.
4. Do not invent personal experiences or facts.
5. Never claim to know someone's actual emotions.
6. Generate suggestions only. Never send messages.
7. If context is insufficient, keep the reply neutral.
"""

        if style_profile:
            avg_words = style_profile.get(
                "average_words_per_message"
            )

            if avg_words:
                prompt += (
                    f"\nThe user's average message length "
                    f"is approximately {avg_words} words."
                )

            samples = style_profile.get("sample_messages", [])

            if samples:
                prompt += "\nExamples of the user's writing style:\n"

                for sample in samples[:5]:
                    prompt += f"- {sample}\n"

        return prompt

    async def generate_reply(
        self,
        messages: list,
        contact_name: str = "the contact",
        style_profile: dict = None
    ) -> str:

        if not messages:
            raise ValueError("Conversation messages are required")

        if self.provider == "mock":
            return self.generate_mock_reply(messages)

        if self.provider == "databricks":
            return await self.generate_databricks_reply(
                messages=messages,
                contact_name=contact_name,
                style_profile=style_profile
            )

        raise ValueError(
            f"Unsupported AI provider: {self.provider}"
        )

    def generate_mock_reply(self, messages: list) -> str:

        last_message = messages[-1].get("content", "").lower()

        if "hello" in last_message or "hi" in last_message:
            return "Hey! How are you doing?"

        if "how are you" in last_message:
            return "I'm doing good! How about you?"

        if "thank" in last_message:
            return "You're welcome!"

        if "busy" in last_message:
            return "No problem. Let me know when you're free."

        return "Got it! I'll get back to you."

    async def generate_databricks_reply(
        self,
        messages: list,
        contact_name: str,
        style_profile: dict = None
    ) -> str:

        if not settings.DATABRICKS_HOST:
            raise ValueError("DATABRICKS_HOST is not configured")

        if not settings.DATABRICKS_TOKEN:
            raise ValueError("DATABRICKS_TOKEN is not configured")

        if not settings.DATABRICKS_SERVING_ENDPOINT:
            raise ValueError(
                "DATABRICKS_SERVING_ENDPOINT is not configured"
            )

        url = (
            f"{settings.DATABRICKS_HOST}/serving-endpoints/"
            f"{settings.DATABRICKS_SERVING_ENDPOINT}/invocations"
        )

        system_prompt = self.build_system_prompt(
            contact_name=contact_name,
            style_profile=style_profile
        )

        request_messages = [
            {
                "role": "system",
                "content": system_prompt
            }
        ]

        for message in messages:
            role = message.get("role")

            if role not in ("user", "assistant"):
                continue

            request_messages.append({
                "role": role,
                "content": message.get("content", "")
            })

        payload = {
            "messages": request_messages,
            "max_tokens": 300,
            "temperature": 0.7
        }

        headers = {
            "Authorization": f"Bearer {settings.DATABRICKS_TOKEN}",
            "Content-Type": "application/json"
        }

        async with httpx.AsyncClient(timeout=60.0) as client:

            response = await client.post(
                url,
                headers=headers,
                json=payload
            )

            response.raise_for_status()

            result = response.json()

        try:
            return result["choices"][0]["message"]["content"].strip()

        except (KeyError, IndexError, TypeError, AttributeError):
            raise ValueError(
                "Unexpected Databricks response format. "
                "Check your serving endpoint schema."
            )


ai_engine = AIEngine()