"""
embeddings.py
-------------
Thin wrapper around the Azure OpenAI Embeddings API.

One function — embed_texts() — accepts a list of strings and returns a
list of float vectors, batching calls to stay within the API's per-request
token limits.
"""

import time
from typing import Any

from openai import AzureOpenAI

import config

# Initialise the client once at import time (reads from config)
_client = AzureOpenAI(
    azure_endpoint=config.AZURE_OPENAI_ENDPOINT,
    api_key=config.AZURE_OPENAI_API_KEY,
    api_version=config.AZURE_OPENAI_API_VERSION,
)

# The Embeddings API accepts up to 2048 inputs per request; keep headroom.
_BATCH_SIZE = 16


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings for a list of strings.

    Parameters
    ----------
    texts : list[str]
        Plain-text strings to embed (already cleaned / built by the caller).

    Returns
    -------
    list[list[float]]
        One embedding vector per input string, in the same order.
    """
    all_embeddings: list[list[float]] = []

    for batch_start in range(0, len(texts), _BATCH_SIZE):
        batch = texts[batch_start : batch_start + _BATCH_SIZE]

        response = _client.embeddings.create(
            model=config.AZURE_OPENAI_EMBEDDING_DEPLOYMENT,
            input=batch,
        )

        # Results are returned sorted by index, so we can extend directly.
        batch_embeddings = [item.embedding for item in sorted(response.data, key=lambda x: x.index)]
        all_embeddings.extend(batch_embeddings)

        print(
            f"[Embeddings] Embedded batch {batch_start + 1}–"
            f"{min(batch_start + _BATCH_SIZE, len(texts))} of {len(texts)}"
        )

        # Respect rate limits between batches
        if batch_start + _BATCH_SIZE < len(texts):
            time.sleep(0.5)

    return all_embeddings


def embed_single(text: str) -> list[float]:
    """Convenience wrapper for embedding a single string (e.g. a query)."""
    return embed_texts([text])[0]
