from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document as LCDocument
from db.redis_client import cache_delete_prefix
from langchain_community.document_loaders import RecursiveUrlLoader
from bs4 import BeautifulSoup
from services.vector_store import vector_store
import pypdf
import io


def load_pdf_pages(data: bytes, file_path: str) -> list[LCDocument]:
    reader = pypdf.PdfReader(io.BytesIO(data))  # read from bytes, not a path
    docs = [
        LCDocument(
            page_content=page.extract_text() or "",
            metadata={"source": file_path, "page": i},
        )
        for i, page in enumerate(reader.pages)
    ]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        add_start_index=True,
    )
    return splitter.split_documents(docs)  # list[Document], each a chunk


def _extract(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["nav", "header", "footer", "script", "style"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)


def load_and_chunk(url):
    loader = RecursiveUrlLoader(
        url=url,
        max_depth=2,
        extractor=_extract,
        prevent_outside=True,
        timeout=20,
    )
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        add_start_index=True,
    )
    return splitter.split_documents(docs)  # list[Document], each a chunk


async def _store(chunks) -> int:
    await vector_store.aadd_documents(chunks)
    # New knowledge added → drop cached retrievals and answers.
    await cache_delete_prefix("retrieval")
    await cache_delete_prefix("airesp")
    return len(chunks)


async def ingest_url(url: str) -> int:
    return await _store(load_and_chunk([url]))


async def ingest_pdf(data: bytes, filename: str) -> int:
    return await _store(load_pdf_pages(data, filename))
