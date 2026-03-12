"""
main.py
-------
End-to-end orchestration for the Volunteer Matching pipeline.

Steps
-----
1. [DB]         Seed SQLite with volunteer profiles and opportunities
2. [DB]         Load all volunteer profiles from SQLite
3. [Embeddings] Build a text representation of each profile
4. [Embeddings] Call Azure OpenAI to generate embedding vectors
5. [Search]     Create (or update) the Azure AI Search vector index
6. [Search]     Upload volunteer documents + their embeddings
7. [Query]      For each opportunity, embed its description and find
                the top-3 matching volunteers via vector similarity search

Run:
    python main.py
"""

from database import (
    get_opportunities,
    get_volunteers,
    init_db,
    opportunity_to_text,
    volunteer_to_text,
)
from embeddings import embed_single, embed_texts
from vector_store import create_or_update_index, search_volunteers, upload_volunteer_documents


# ---------------------------------------------------------------------------
# Step 1 & 2 — Database
# ---------------------------------------------------------------------------


def step_load_profiles() -> tuple[list[dict], list[dict]]:
    print("\n=== Step 1: Initialise SQLite database ===")
    init_db()

    print("\n=== Step 2: Load profiles from database ===")
    volunteers = get_volunteers()
    opportunities = get_opportunities()
    print(f"[DB] Loaded {len(volunteers)} volunteer profiles.")
    print(f"[DB] Loaded {len(opportunities)} opportunities.")
    return volunteers, opportunities


# ---------------------------------------------------------------------------
# Step 3 & 4 — Embeddings
# ---------------------------------------------------------------------------


def step_embed_volunteers(volunteers: list[dict]) -> list[list[float]]:
    print("\n=== Steps 3–4: Build text + generate embeddings ===")
    texts = [volunteer_to_text(v) for v in volunteers]

    print("[Embeddings] Sample volunteer text:")
    print(f"  → {texts[0]}")

    embeddings = embed_texts(texts)
    print(f"[Embeddings] Generated {len(embeddings)} vectors (dim={len(embeddings[0])}).")
    return embeddings


# ---------------------------------------------------------------------------
# Step 5 & 6 — Vector store
# ---------------------------------------------------------------------------


def step_index_volunteers(volunteers: list[dict], embeddings: list[list[float]]) -> None:
    print("\n=== Step 5: Create/update Azure AI Search index ===")
    create_or_update_index()

    print("\n=== Step 6: Upload volunteer documents + embeddings ===")
    upload_volunteer_documents(volunteers, embeddings)


# ---------------------------------------------------------------------------
# Step 7 — Query
# ---------------------------------------------------------------------------


def step_match_opportunities(opportunities: list[dict]) -> None:
    print("\n=== Step 7: Match opportunities to volunteers ===")

    for opp in opportunities:
        opp_text = opportunity_to_text(opp)
        query_vector = embed_single(opp_text)
        matches = search_volunteers(query_vector, top_k=3)

        print(f"\n  Opportunity : {opp['title']} ({opp['location']})")
        print(f"  Description : {opp['description'][:80]}…")
        print("  Top matches :")
        for rank, m in enumerate(matches, start=1):
            print(
                f"    {rank}. {m['name']} | {m['location']} | "
                f"Skills: {m['skills']} | Score: {m['score']:.4f}"
            )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    print("╔══════════════════════════════════════════════════╗")
    print("║         Volunteer Matching Pipeline               ║")
    print("╚══════════════════════════════════════════════════╝")

    volunteers, opportunities = step_load_profiles()
    embeddings = step_embed_volunteers(volunteers)
    step_index_volunteers(volunteers, embeddings)
    step_match_opportunities(opportunities)

    print("\n✓ Pipeline complete.")


if __name__ == "__main__":
    main()
