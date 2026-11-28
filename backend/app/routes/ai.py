
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.databricks_service import (
    DatabricksConfigurationError,
    DatabricksInferenceError,
    generate_replies,
)

router = APIRouter(
    prefix="/ai",
    tags=["AI Features"]
)


# -----------------------------------------
# REQUEST MODELS
# -----------------------------------------

class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(
        min_length=1,
        max_length=5000
    )


class AIReplyRequest(BaseModel):
    conversation_id: str = Field(
        min_length=1,
        max_length=200
    )

    contact_name: str = Field(
        default="Contact",
        min_length=1,
        max_length=200
    )

    latest_message: str = Field(
        min_length=1,
        max_length=5000
    )

    tone: Literal[
        "friendly",
        "playful",
        "romantic",
        "confident",
        "professional"
    ] = "friendly"

    history: list[ConversationMessage] = Field(
        default_factory=list,
        max_length=20
    )


# -----------------------------------------
# RESPONSE MODELS
# -----------------------------------------

class ReplySuggestion(BaseModel):
    id: str
    text: str
    tone: str


class AIReplyResponse(BaseModel):
    conversation_id: str
    provider: str
    model: str
    suggestions: list[ReplySuggestion]


# -----------------------------------------
# GENERATE AI REPLIES
# -----------------------------------------

@router.post(
    "/replies",
    response_model=AIReplyResponse
)
async def generate_ai_replies(
    request: AIReplyRequest
):
    """
    Generate three context-aware reply suggestions
    using Databricks Model Serving.
    """

    try:
        result = await generate_replies(
            latest_message=request.latest_message,
            tone=request.tone,
            contact_name=request.contact_name,
            history=[
                item.model_dump() if hasattr(item, "model_dump") else item.dict()
                for item in request.history
            ]
        )

        suggestions = [
            ReplySuggestion(
                id=f"suggestion-{index + 1}",
                text=suggestion,
                tone=request.tone
            )
            for index, suggestion in enumerate(
                result["suggestions"]
            )
        ]

        return AIReplyResponse(
            conversation_id=request.conversation_id,
            provider=result["provider"],
            model=result["model"],
            suggestions=suggestions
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
            detail="Unexpected error while generating AI replies."
        ) from exc
