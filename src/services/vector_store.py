from langchain_postgres import PGVector
from core.config import settings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from sqlalchemy.ext.asyncio import create_async_engine

DATABASE_URL = settings.database_url

engine = create_async_engine(DATABASE_URL)
_embeddings = GoogleGenerativeAIEmbeddings(
    model="models/gemini-embedding-001",
    google_api_key=settings.google_api_key,
    task_type="retrieval_document",  # documents; queries handled at search time
)

vector_store = PGVector(
    embeddings=_embeddings,
    collection_name="documents",
    connection=engine,
    use_jsonb=True,
)
