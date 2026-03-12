# Volunteer Matching — Sample Pipeline

A minimal, interview-friendly project that demonstrates the end-to-end flow for semantic volunteer matching using:

| Component | Technology |
|---|---|
| Source database | SQLite (local, zero-config) |
| Embedding model | Azure OpenAI (`text-embedding-ada-002`) |
| Vector store | Azure AI Search (HNSW index) |

---

## Pipeline overview

```
SQLite DB
  │
  ├─ volunteers table ──► volunteer_to_text() ──► Azure OpenAI Embeddings
  │                                                        │
  │                                               Azure AI Search index
  │                                                        │
  └─ opportunities table ──► opportunity_to_text() ──► embed ──► vector search
                                                                       │
                                                              Top-k matching volunteers
```

### Steps (in `main.py`)

| # | Step | Module |
|---|---|---|
| 1 | Seed SQLite with volunteer profiles & opportunities | `database.py` |
| 2 | Load all volunteer profiles from the database | `database.py` |
| 3 | Build a natural-language text string per profile | `database.py` |
| 4 | Call Azure OpenAI to generate 1536-dim embedding vectors | `embeddings.py` |
| 5 | Create (or update) the Azure AI Search index schema | `vector_store.py` |
| 6 | Upload volunteer documents + embeddings to the index | `vector_store.py` |
| 7 | For each opportunity, embed its description and find top-3 volunteer matches | `vector_store.py` |

---

## Project structure

```
volunteer-matching/
├── .env.example        # copy to .env and fill in your keys
├── config.py           # reads environment variables
├── database.py         # SQLite setup, seed data, text builders
├── embeddings.py       # Azure OpenAI embedding calls (batched)
├── vector_store.py     # Azure AI Search index + upload + query
├── main.py             # end-to-end orchestration
└── requirements.txt
```

---

## Quick start

### 1 — Prerequisites

- Python 3.11+
- An **Azure OpenAI** resource with an embeddings deployment (e.g. `text-embedding-ada-002`)
- An **Azure AI Search** resource (Free or Basic tier works)

### 2 — Clone & install

```bash
git clone <repo-url>
cd volunteer-matching
pip install -r requirements.txt
```

### 3 — Configure environment

```bash
cp .env.example .env
# Edit .env and fill in your Azure endpoints and keys
```

`.env` values:

| Variable | Description |
|---|---|
| `AZURE_OPENAI_ENDPOINT` | Your Azure OpenAI resource endpoint |
| `AZURE_OPENAI_API_KEY` | API key for the resource |
| `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` | Deployment name (default: `text-embedding-ada-002`) |
| `AZURE_OPENAI_API_VERSION` | API version (default: `2024-02-01`) |
| `AZURE_SEARCH_ENDPOINT` | Your Azure AI Search endpoint |
| `AZURE_SEARCH_API_KEY` | Admin key for the search service |
| `AZURE_SEARCH_INDEX_NAME` | Index name to create (default: `volunteer-profiles`) |
| `SQLITE_DB_PATH` | Local SQLite file path (default: `volunteers.db`) |

### 4 — Run the pipeline

```bash
python main.py
```

Expected output (abbreviated):

```
╔══════════════════════════════════════════════════╗
║         Volunteer Matching Pipeline               ║
╚══════════════════════════════════════════════════╝

=== Step 1: Initialise SQLite database ===
[DB] Initialised 'volunteers.db' with seed data.

=== Step 2: Load profiles from database ===
[DB] Loaded 8 volunteer profiles.
[DB] Loaded 8 opportunities.

=== Steps 3–4: Build text + generate embeddings ===
[Embeddings] Sample volunteer text:
  → Alice Johnson is a volunteer based in Seattle, WA available weekends. Skills: Python, data analysis...
[Embeddings] Embedded batch 1–8 of 8
[Embeddings] Generated 8 vectors (dim=1536).

=== Step 5: Create/update Azure AI Search index ===
[Search] Index 'volunteer-profiles' created/updated.

=== Step 6: Upload volunteer documents + embeddings ===
[Search] Uploaded 8/8 documents.

=== Step 7: Match opportunities to volunteers ===

  Opportunity : STEM Mentor for High School Students (Seattle, WA)
  Top matches :
    1. Alice Johnson    | Seattle, WA | Skills: Python, data analysis...  | Score: 0.9312
    2. Emma Chen        | Bellevue, WA| Skills: curriculum development... | Score: 0.8841
    3. Liam Foster      | Remote      | Skills: web development...        | Score: 0.8610

✓ Pipeline complete.
```

---

## Key design decisions

**Why SQLite?**  
Zero-config, no server required. In production, swap `database.py` for a Postgres or Cosmos DB reader — the rest of the pipeline is unchanged.

**Why natural-language text for embeddings?**  
`volunteer_to_text()` and `opportunity_to_text()` convert structured rows into sentences. This gives the embedding model full context rather than a bag of keywords.

**Why Azure AI Search (HNSW)?**  
HNSW (Hierarchical Navigable Small World) gives approximate nearest-neighbour search at sub-millisecond latency even at large scale. Azure AI Search handles index management, filtering, and hybrid (keyword + vector) search in one service.

**Batch embedding upload**  
`embeddings.py` sends texts in batches of 16 to avoid hitting per-request token limits, with a 0.5 s pause between batches to respect rate limits.
