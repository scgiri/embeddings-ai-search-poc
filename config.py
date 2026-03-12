import os
from dotenv import load_dotenv

load_dotenv()

# Azure OpenAI
AZURE_OPENAI_ENDPOINT: str = os.environ["AZURE_OPENAI_ENDPOINT"]
AZURE_OPENAI_API_KEY: str = os.environ["AZURE_OPENAI_API_KEY"]
AZURE_OPENAI_EMBEDDING_DEPLOYMENT: str = os.environ.get(
    "AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-ada-002"
)
AZURE_OPENAI_API_VERSION: str = os.environ.get("AZURE_OPENAI_API_VERSION", "2024-02-01")

# Azure AI Search
AZURE_SEARCH_ENDPOINT: str = os.environ["AZURE_SEARCH_ENDPOINT"]
AZURE_SEARCH_API_KEY: str = os.environ["AZURE_SEARCH_API_KEY"]
AZURE_SEARCH_INDEX_NAME: str = os.environ.get("AZURE_SEARCH_INDEX_NAME", "volunteer-profiles")

# SQLite
SQLITE_DB_PATH: str = os.environ.get("SQLITE_DB_PATH", "volunteers.db")

# ada-002 produces 1536-dim vectors; text-embedding-3-small can be 1536 as well
EMBEDDING_DIMENSIONS: int = 1536
