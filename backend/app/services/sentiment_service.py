
import json
import re

from app.services.databricks_service import (
    generate_text,
    DatabricksInferenceError,
)


# -----------------------------------------
# SENTIMENT LABELS
# -----------------------------------------

ALLOWED_SENTIMENTS = {
    "positive",
    "negative",
    "neutral",
    "mixed",
}

ALLOWED_EMOTIONS = {
    "happiness",
    "sadness",
    "anger",
    "fear",
    "surprise",
    "disgust",
    "excitement",
    "gratitude",
    "frustration",
    "loneliness",
    "anxiety",
    "hope",
    "confusion",
    "affection",
    "neutral",
}


# -----------------------------------------
# PARSE MODEL RESPONSE
# -----------------------------------------

def parse_sentiment_response(content):

    if isinstance(content, dict):
        result = content

    else:
        text = str(content).strip()

        text = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            text,
            flags=re.IGNORECASE,
        ).strip()

        try:
            result = json.loads(text)

        except json.JSONDecodeError as exc:
            raise DatabricksInferenceError(
                "Databricks returned invalid sentiment JSON."
            ) from exc

    if not isinstance(result, dict):
        raise DatabricksInferenceError(
            "Sentiment response must be a JSON object."
        )

    sentiment = str(
        result.get("sentiment", "")
    ).lower().strip()

    if sentiment not in ALLOWED_SENTIMENTS:
        raise DatabricksInferenceError(
            "Invalid sentiment label returned by the model."
        )

    try:
        confidence = float(result.get("confidence"))

    except (TypeError, ValueError) as exc:
        raise DatabricksInferenceError(
            "Invalid confidence score returned by the model."
        ) from exc

    if not 0 <= confidence <= 1:
        raise DatabricksInferenceError(
            "Confidence must be between 0 and 1."
        )

    emotions = result.get("emotions", [])

    if not isinstance(emotions, list):
        raise DatabricksInferenceError(
            "Emotions must be returned as a list."
        )

    cleaned_emotions = []

    for emotion in emotions:
        emotion = str(emotion).lower().strip()

        if emotion in ALLOWED_EMOTIONS:
            cleaned_emotions.append(emotion)

    explanation = str(
        result.get("explanation", "")
    ).strip()

    cues = result.get("textual_cues", [])

    if not isinstance(cues, list):
        cues = []

    cleaned_cues = [
        str(cue).strip()
        for cue in cues
        if str(cue).strip()
    ][:5]

    return {
        "sentiment": sentiment,
        "confidence": confidence,
        "emotions": list(dict.fromkeys(cleaned_emotions)),
        "explanation": explanation,
        "textual_cues": cleaned_cues,
    }


# -----------------------------------------
# ANALYZE SENTIMENT
# -----------------------------------------

async def analyze_sentiment(message, context=None):

    system_prompt = """
You are a careful text sentiment and emotion analysis assistant.

Analyze the supplied message and return a structured JSON result.

Classify sentiment using exactly one of:
positive, negative, neutral, mixed.

Identify applicable emotions from:
happiness, sadness, anger, fear, surprise, disgust,
excitement, gratitude, frustration, loneliness,
anxiety, hope, confusion, affection, neutral.

Rules:
1. Analyze only the text provided.
2. Do not claim to know the sender's actual mental state.
3. Do not assume sarcasm or hidden intentions without evidence.
4. A short or ambiguous message may have low confidence.
5. Use mixed sentiment when positive and negative signals coexist.
6. Confidence must be a number between 0 and 1.
7. Explain the classification briefly.
8. Include up to five short textual cues.
9. Do not invent information from conversation context.
10. Return only valid JSON.

Required format:

{
  "sentiment": "positive",
  "confidence": 0.90,
  "emotions": ["happiness", "gratitude"],
  "explanation": "The message expresses appreciation.",
  "textual_cues": ["thank you", "really appreciate it"]
}
"""

    user_content = {
        "message": message,
        "context": context or [],
    }

    input_messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "input_text",
                    "text": json.dumps(user_content),
                }
            ],
        }
    ]

    result = await generate_text(
        instructions=system_prompt,
        input_messages=input_messages,
        max_output_tokens=500,
    )

    sentiment_result = parse_sentiment_response(
        result["content"]
    )

    sentiment_result["provider"] = result["provider"]

    return sentiment_result