from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document as LCDocument

from pathlib import Path
from db.database import SessionLocal
from db.models import Document
from services.embeddings import embed
import os
import asyncio
import pypdf
import io

out = Path("data/company.jsonl")
out.parent.mkdir(parents=True, exist_ok=True)


os.environ["USER_AGENT"] = "vention-rag-demo (internship project)"
URLS = [
    "https://ventionteams.com/",
    "https://ventionteams.com/software-development",
    "https://ventionteams.com/company",
    "https://ventionteams.com/company/how-we-work",
    "https://ventionteams.com/company/corporate-social-responsibility",
    "https://ventionteams.com/peace-of-mind/promise",
    "https://ventionteams.com/our-partnerships",
    "https://ventionteams.com/peace-of-mind",
    # add a few more real pages — services, about, a case study, etc.
]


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


def load_and_chunk(url):
    loader = WebBaseLoader(url)
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        add_start_index=True,
    )
    return splitter.split_documents(docs)  # list[Document], each a chunk


async def _store(chunks) -> int:
    async with SessionLocal() as db:
        for i, chunk in enumerate(chunks, 1):
            db.add(
                Document(
                    content=chunk.page_content,
                    source=chunk.metadata["source"],
                    embedding=await embed(chunk.page_content),
                )
            )
            await asyncio.sleep(2)  # pace under the rate limit
        await db.commit()
    return len(chunks)


async def ingest_url(url: str) -> int:
    return await _store(load_and_chunk([url]))


async def ingest_pdf(data: bytes, filename: str) -> int:
    return await _store(load_pdf_pages(data, filename))


# if __name__ == "__main__":
# asyncio.run(ingest(chunks))

# if __name__ == "__main__":
#     chunks = load_and_chunk()
#     print(f"{len(chunks)} chunks")
#     with Path("data/company.jsonl").open("w", encoding="utf-8") as f:
#         for chunk in chunks:
#             f.write(json.dumps({
#                 "text": chunk.page_content.strip(),
#                 "source": chunk.metadata["source"],
#             }) + "\n")

#     print(f"Wrote {len(chunks)} chunks to {out}")
