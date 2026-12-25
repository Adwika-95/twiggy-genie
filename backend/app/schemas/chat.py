
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=2000,
        description="Message sent by the user to Genie.",
    )

    conversation_id: int | None = Field(
        default=None,
        gt=0,
        description="Existing conversation ID, if continuing a chat.",
    )


class ChatResponse(BaseModel):
    conversation_id: int
    response: str
