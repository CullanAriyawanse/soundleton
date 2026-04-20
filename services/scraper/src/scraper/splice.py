"""Splice.com sample scraper — NOT YET IMPLEMENTED.

This module is a placeholder for a future feature that will:
  1. Accept a CLAP audio embedding as input
  2. Search Splice.com for similar samples using Playwright (headless Chrome)
  3. Return a list of matching sample metadata (name, pack, URL, tags)

When you are ready to implement this feature, the recommended approach is:
  - Log into Splice using Playwright's persistent browser context (to preserve auth)
  - Navigate to https://splice.com/sounds/search
  - Use the "Similar sounds" upload feature or the search bar with text descriptions
  - Extract sample metadata from the search results DOM
  - Return results in the same SampleResult schema used by the local sample-api

For now, all public functions raise NotImplementedError so the service can be
built and deployed without breaking the rest of the system.
"""

from dataclasses import dataclass


@dataclass
class SpliceSampleResult:
    """Metadata for a sample found on Splice.com."""

    name: str
    pack: str
    url: str
    tags: list[str]
    preview_url: str


async def search_by_audio(audio_embedding: list[float]) -> list[SpliceSampleResult]:
    """Search Splice for samples similar to the given CLAP embedding.

    Args:
        audio_embedding: A 512-dimensional CLAP embedding vector.

    Returns:
        A list of SpliceSampleResult objects.

    Raises:
        NotImplementedError: This feature is not yet implemented.
    """
    raise NotImplementedError(
        "Splice.com scraping is not yet implemented. "
        "See the docstring in this module for implementation guidance."
    )


async def search_by_text(query: str) -> list[SpliceSampleResult]:
    """Search Splice for samples matching the given text description.

    Args:
        query: A text description of the desired sound (e.g. 'warm analog bass').

    Returns:
        A list of SpliceSampleResult objects.

    Raises:
        NotImplementedError: This feature is not yet implemented.
    """
    raise NotImplementedError(
        "Splice.com scraping is not yet implemented. "
        "See the docstring in this module for implementation guidance."
    )
