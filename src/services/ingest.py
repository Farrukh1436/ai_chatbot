import logging
import asyncio
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document as LCDocument
from db.redis_client import cache_delete_prefix
from langchain_community.document_loaders import RecursiveUrlLoader
from bs4 import BeautifulSoup
from services.vector_store import vector_store
import pypdf
import io

logger = logging.getLogger(__name__)


def load_pdf_pages(data: bytes, file_path: str) -> list[LCDocument]:
    logger.info("Loading PDF pages from %s (%d bytes)", file_path, len(data))
    reader = pypdf.PdfReader(io.BytesIO(data))  # read from bytes, not a path
    docs = [
        LCDocument(
            page_content=page.extract_text() or "",
            metadata={"source": file_path, "page": i},
        )
        for i, page in enumerate(reader.pages)
    ]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1500,
        chunk_overlap=200,
        add_start_index=True,
    )
    chunks = splitter.split_documents(docs)  # list[Document], each a chunk
    logger.info("PDF %s split into %d chunks from %d pages", file_path, len(chunks), len(docs))
    return chunks


def _extract(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["nav", "header", "footer", "script", "style"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)



async def load_and_chunk(url: str) -> list[LCDocument]:
    logger.info("Loading and chunking URL: %s", url)
    return await asyncio.to_thread(_load_and_chunk_sync, url)

def _load_and_chunk_sync(url: str) -> list[LCDocument]:
    loader = RecursiveUrlLoader(url=url, max_depth=1, extractor=_extract,
                                prevent_outside=True, timeout=20)
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=1500, chunk_overlap=200, add_start_index=True)
    chunks = splitter.split_documents(docs)
    logger.info("Loaded %d docs, %d chunks from %s", len(docs), len(chunks), url)
    return chunks


async def _store(chunks) -> int:
    logger.info("Storing %d chunks into vector store", len(chunks))
    await vector_store.aadd_documents(chunks)
    # New knowledge added → drop cached retrievals and answers.
    await cache_delete_prefix("retrieval")
    await cache_delete_prefix("airesp")
    logger.info("Stored %d chunks and invalidated retrieval/airesp caches", len(chunks))
    return len(chunks)


async def ingest_url(url: str) -> int:
    logger.info("Ingesting URL: %s", url)
    return await _store(await load_and_chunk(url))


async def ingest_pdf(data: bytes, filename: str) -> int:
    logger.info("Ingesting PDF: %s (%d bytes)", filename, len(data))
    return await _store(load_pdf_pages(data, filename))
