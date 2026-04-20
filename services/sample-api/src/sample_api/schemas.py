"""Pydantic request / response models for the sample search API."""

from pydantic import BaseModel, Field


class SampleResult(BaseModel):
    """A single sample from the similarity search results."""

    path: str = Field(description="Absolute path to the audio file on the host machine")
    score: float = Field(description="Cosine similarity score between 0.0 and 1.0")
    pack: str = Field(description="Ableton pack or top-level folder name")
    category: str = Field(description="Sub-folder path within the pack (may be empty)")
    source: str = Field(
        description="Origin of the sample: 'factory', 'user_library', 'ostirus', 'osiris'"
    )


class SearchResponse(BaseModel):
    """Response returned by POST /search."""

    results: list[SampleResult] = Field(
        description="Ranked list of similar samples, most similar first"
    )
    query_duration_ms: float = Field(
        description="Time taken to embed the query and search Qdrant, in milliseconds"
    )
