"""Pydantic models for the knowledge API request/response contracts."""

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    """A natural language question about Ableton effects or production techniques."""

    question: str = Field(
        min_length=1,
        description="e.g. 'I want to dampen the sound of this sample, what effects should I use?'",
    )
    # Number of knowledge chunks to retrieve from Qdrant before generating the answer
    top_k: int = Field(default=4, ge=1, le=20)


class SourceChunk(BaseModel):
    """A knowledge chunk that was retrieved and used to generate the answer."""

    text: str
    source: str = Field(description="'user' for human-taught facts, 'seed' for built-in knowledge")


class AskResponse(BaseModel):
    """The generated answer plus the source chunks it was based on."""

    answer: str
    sources: list[SourceChunk]


class TeachRequest(BaseModel):
    """A user-provided statement to inject into the knowledge base."""

    statement: str = Field(
        min_length=10,
        description="e.g. 'Using EQ Eight and setting highs and mediums to 0 will significantly dampen the sound'",
    )


class TeachResponse(BaseModel):
    """Confirmation that the statement was stored."""

    stored: bool
    message: str
