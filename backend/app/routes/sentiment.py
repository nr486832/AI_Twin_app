from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.sentiment_service import (
    analyze_sentiment,
)

from app.services.databricks_service import (
    DatabricksConfigurationError,
    DatabricksInferenceError,
)


router = APIRouter(
    prefix="/sentiment",
    tags=["Sentiment Analysis"]
)


# -----------------------------------------
# REQUEST MODELS
# -----------------------------------------

class SentimentContextMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(
        min_length=1,
        max_length=5000
    )


class SentimentRequest(BaseModel):
    conversation_id: str = Field(
        min_length=1,
        max_length=200
    )

    message: str = Field(
        min_length=1,
        max_length=5000
    )

    context: list[SentimentContextMessage] = Field(
        default_factory=list,
        max_length=20
    )


# -----------------------------------------
# RESPONSE MODELS
# -----------------------------------------

class SentimentResponse(BaseModel):
    conversation_id: str

    sentiment: Literal[
        "positive",
        "negative",
        "neutral",
        "mixed"
    ]

    confidence: float = Field(
        ge=0,
        le=1
    )

    emotions: list[str]

    explanation: str

    textual_cues: list[str]

    provider: str = "Databricks"


# -----------------------------------------
# ANALYZE SENTIMENT ENDPOINT
# -----------------------------------------

@router.post(
    "/analyze",
    response_model=SentimentResponse
)
async def analyze_message_sentiment(
    request: SentimentRequest
):
    """
    Analyze message sentiment and emotions
    using Databricks Model Serving.
    """

    try:
        result = await analyze_sentiment(
            message=request.message,
            context=[
                item.model_dump()
                if hasattr(item, "model_dump")
                else item.dict()
                for item in request.context
            ]
        )

        return SentimentResponse(
            conversation_id=request.conversation_id,
            sentiment=result["sentiment"],
            confidence=result["confidence"],
            emotions=result["emotions"],
            explanation=result["explanation"],
            textual_cues=result["textual_cues"],
            provider="Databricks"
        )

    except DatabricksConfigurationError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc)
        ) from exc

    except DatabricksInferenceError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unexpected error during sentiment analysis."
        ) from exc