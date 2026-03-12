"""
vector_store.py
---------------
Creates and manages an Azure AI Search index that holds volunteer-profile
documents with a vector field for similarity search.

Public API:
  create_or_update_index()  — idempotently create the index schema
  upload_volunteer_documents()  — upsert profile + embedding documents
  search_volunteers()  — vector-similarity search returning top-k profiles
"""

from typing import Any

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)
from azure.search.documents.models import VectorizedQuery

import config

# ---------------------------------------------------------------------------
# Clients (created once at import time)
# ---------------------------------------------------------------------------

_credential = AzureKeyCredential(config.AZURE_SEARCH_API_KEY)

_index_client = SearchIndexClient(
    endpoint=config.AZURE_SEARCH_ENDPOINT,
    credential=_credential,
)

_search_client = SearchClient(
    endpoint=config.AZURE_SEARCH_ENDPOINT,
    index_name=config.AZURE_SEARCH_INDEX_NAME,
    credential=_credential,
)

# ---------------------------------------------------------------------------
# Index schema
# ---------------------------------------------------------------------------

_VECTOR_PROFILE_NAME = "volunteer-hnsw-profile"
_VECTOR_ALGO_NAME = "volunteer-hnsw"


def create_or_update_index() -> None:
    """
    Idempotently create (or update) the Azure AI Search index.

    Schema
    ------
    id          – key field (volunteer id, e.g. "v001")
    name        – retrievable / searchable text
    skills      – retrievable / filterable text
    interests   – retrievable text
    availability– retrievable text
    location    – retrievable / filterable text
    profile_text– the full natural-language text used for embedding
    embedding   – 1536-dim float vector for similarity search
    """
    fields = [
        SimpleField(
            name="id",
            type=SearchFieldDataType.String,
            key=True,
            filterable=True,
        ),
        SearchableField(name="name", type=SearchFieldDataType.String),
        SearchableField(name="skills", type=SearchFieldDataType.String, filterable=True),
        SearchableField(name="interests", type=SearchFieldDataType.String),
        SimpleField(name="availability", type=SearchFieldDataType.String, retrievable=True),
        SimpleField(name="location", type=SearchFieldDataType.String, filterable=True, retrievable=True),
        SearchableField(name="profile_text", type=SearchFieldDataType.String),
        SearchField(
            name="embedding",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=config.EMBEDDING_DIMENSIONS,
            vector_search_profile_name=_VECTOR_PROFILE_NAME,
        ),
    ]

    vector_search = VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(name=_VECTOR_ALGO_NAME),
        ],
        profiles=[
            VectorSearchProfile(
                name=_VECTOR_PROFILE_NAME,
                algorithm_configuration_name=_VECTOR_ALGO_NAME,
            )
        ],
    )

    index = SearchIndex(
        name=config.AZURE_SEARCH_INDEX_NAME,
        fields=fields,
        vector_search=vector_search,
    )

    result = _index_client.create_or_update_index(index)
    print(f"[Search] Index '{result.name}' created/updated.")


# ---------------------------------------------------------------------------
# Document upload
# ---------------------------------------------------------------------------


def upload_volunteer_documents(
    volunteers: list[dict[str, Any]],
    embeddings: list[list[float]],
) -> None:
    """
    Upsert volunteer documents (profiles + their embeddings) into the index.

    Parameters
    ----------
    volunteers : list[dict]
        Raw volunteer rows from the database.
    embeddings : list[list[float]]
        Embedding vectors in the same order as volunteers.
    """
    if len(volunteers) != len(embeddings):
        raise ValueError("volunteers and embeddings lists must have the same length.")

    docs = []
    for volunteer, vector in zip(volunteers, embeddings):
        doc = {
            "id": volunteer["id"],
            "name": volunteer["name"],
            "skills": volunteer["skills"],
            "interests": volunteer["interests"],
            "availability": volunteer["availability"],
            "location": volunteer["location"],
            "profile_text": (
                f"{volunteer['name']} is a volunteer based in {volunteer['location']} "
                f"available {volunteer['availability']}. "
                f"Skills: {volunteer['skills']}. "
                f"Interests: {volunteer['interests']}."
            ),
            "embedding": vector,
        }
        docs.append(doc)

    result = _search_client.upload_documents(documents=docs)
    succeeded = sum(1 for r in result if r.succeeded)
    print(f"[Search] Uploaded {succeeded}/{len(docs)} documents.")


# ---------------------------------------------------------------------------
# Vector similarity search
# ---------------------------------------------------------------------------


def search_volunteers(
    query_embedding: list[float],
    top_k: int = 3,
    location_filter: str | None = None,
) -> list[dict[str, Any]]:
    """
    Find the top-k most similar volunteer profiles for a given query vector.

    Parameters
    ----------
    query_embedding : list[float]
        The embedding of the query text (e.g. an opportunity description).
    top_k : int
        Number of results to return.
    location_filter : str | None
        Optional OData filter, e.g. "location eq 'Seattle, WA'".

    Returns
    -------
    list[dict]
        Matching volunteer documents, each including a @search.score.
    """
    vector_query = VectorizedQuery(
        vector=query_embedding,
        k_nearest_neighbors=top_k,
        fields="embedding",
    )

    results = _search_client.search(
        search_text=None,              # pure vector search — no keyword component
        vector_queries=[vector_query],
        filter=f"location eq '{location_filter}'" if location_filter else None,
        select=["id", "name", "skills", "interests", "availability", "location"],
        top=top_k,
    )

    matches = []
    for r in results:
        match = dict(r)
        match["score"] = r["@search.score"]
        matches.append(match)

    return matches
