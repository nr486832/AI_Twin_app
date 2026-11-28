
import json
import os
import re

from openai import AsyncOpenAI


# -----------------------------------------
# CUSTOM EXCEPTIONS
# -----------------------------------------

class DatabricksConfigurationError(Exception):
    """Raised when Databricks configuration is missing."""
    pass


class DatabricksInferenceError(Exception):
    """Raised when Databricks inference fails."""
    pass


# -----------------------------------------
# CONFIGURATION
# -----------------------------------------

def get_databricks_config():
    host = os.getenv("DATABRICKS_HOST", "").strip().rstrip("/")
    token = os.getenv("DATABRICKS_TOKEN", "").strip()
    model_service = os.getenv(
        "DATABRICKS_MODEL_SERVICE", ""
    ).strip()

    if not host:
        raise DatabricksConfigurationError(
            "DATABRICKS_HOST is missing."
        )

    if not token:
        raise DatabricksConfigurationError(
            "DATABRICKS_TOKEN is missing."
        )

    if not model_service:
        raise DatabricksConfigurationError(
            "DATABRICKS_MODEL_SERVICE is missing."
        )

    if not host.startswith("https://"):
        raise DatabricksConfigurationError(
            "DATABRICKS_HOST must start with https://."
        )

    timeout = int(
        os.getenv("DATABRICKS_TIMEOUT_SECONDS", "60")
    )

    return {
        "host": host,
        "token": token,
        "model_service": model_service,
        "timeout": timeout,
    }


# -----------------------------------------
# CREATE UNITY GATEWAY CLIENT
# -----------------------------------------

def get_databricks_client():
    config = get_databricks_config()

    client = AsyncOpenAI(
        api_key=config["token"],
        base_url=f"{config['host']}/ai-gateway/mlflow/v1",
        timeout=config["timeout"],
    )

    return client, config


# -----------------------------------------
# GENERATE TEXT
# -----------------------------------------

async def generate_text(
    instructions,
    input_messages,
    max_output_tokens=500,
):
    client, config = get_databricks_client()

    try:
        response = await client.responses.create(
            model=config["model_service"],
            instructions=instructions,
            input=input_messages,
            max_output_tokens=max_output_tokens,
        )

        output_text = response.output_text

        if not output_text:
            raise DatabricksInferenceError(
                "Databricks returned an empty response."
            )

        return {
            "provider": "Databricks Unity Gateway",
            "model": config["model_service"],
            "content": output_text,
        }

    except DatabricksInferenceError:
        raise

    except Exception as exc:
        status_code = getattr(exc, "status_code", None)

        if status_code in (401, 403):
            message = (
                "Databricks authentication or model permission failed."
            )
        elif status_code == 404:
            message = (
                "Unity Gateway model service was not found. "
                "Check DATABRICKS_MODEL_SERVICE."
            )
        else:
            message = (
                f"Databricks Unity Gateway request failed: {exc}"
            )

        raise DatabricksInferenceError(message) from exc

    finally:
        await client.close()


# -----------------------------------------
# PARSE AI SUGGESTIONS
# -----------------------------------------

def extract_suggestions(content):
    if isinstance(content, list):
        suggestions = content

    else:
        text = str(content).strip()

        text = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            text,
            flags=re.IGNORECASE,
        ).strip()

        try:
            parsed = json.loads(text)

        except json.JSONDecodeError as exc:
            raise DatabricksInferenceError(
                "Databricks returned invalid JSON."
            ) from exc

        if isinstance(parsed, dict):
            suggestions = parsed.get("suggestions")
        elif isinstance(parsed, list):
            suggestions = parsed
        else:
            suggestions = None

    if not isinstance(suggestions, list):
        raise DatabricksInferenceError(
            "Model response must contain a suggestions list."
        )

    cleaned = []

    for item in suggestions:
        if isinstance(item, str):
            value = item.strip()
        elif isinstance(item, dict):
            value = str(item.get("text", "")).strip()
        else:
            continue

        if value:
            cleaned.append(value)

    if len(cleaned) < 3:
        raise DatabricksInferenceError(
            "The model returned fewer than three valid suggestions."
        )

    return cleaned[:3]


# -----------------------------------------
# GENERATE SMART REPLIES
# -----------------------------------------

async def generate_replies(
    latest_message,
    tone,
    contact_name,
    history=None,
):
    history = history or []

    system_prompt = f"""
You are a helpful personal AI messaging assistant.

Generate exactly three different reply suggestions
for the user's latest incoming message.

Contact name: {contact_name}
Requested tone: {tone}

Supported tones:
- friendly
- playful
- romantic
- confident
- professional

Instructions:
1. Understand the conversation context.
2. Write natural, human-sounding replies.
3. Keep replies relevant to the latest message.
4. Do not invent facts about the user.
5. Do not send messages automatically.
6. Return exactly three suggestions.
7. Return only valid JSON.

Required response format:
{{
    "suggestions": [
        "First reply suggestion",
        "Second reply suggestion",
        "Third reply suggestion"
    ]
}}
"""

    input_messages = []

    # Add previous conversation messages
    for item in history[-20:]:
        role = item.get("role")
        content = item.get("content")

        if role in ("user", "assistant") and content:
            content_type = (
                "input_text"
                if role == "user"
                else "output_text"
            )

            input_messages.append({
                "role": role,
                "content": [
                    {
                        "type": content_type,
                        "text": str(content),
                    }
                ],
            })

    # Add latest incoming message
    input_messages.append({
        "role": "user",
        "content": [
            {
                "type": "input_text",
                "text": latest_message,
            }
        ],
    })

    # Call Databricks Unity Gateway
    result = await generate_text(
        instructions=system_prompt,
        input_messages=input_messages,
        max_output_tokens=500,
    )

    suggestions = extract_suggestions(result["content"])

    return {
        "provider": result["provider"],
        "model": result["model"],
        "suggestions": suggestions,
    }