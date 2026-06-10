from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter


from pathlib import Path
from db.database import SessionLocal
from db.models import Document
from services.embeddings import embed
import os
import asyncio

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


def load_and_chunk():
    loader = WebBaseLoader(URLS)
    docs = loader.load()  # one Document per URL, .page_content + .metadata

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        add_start_index=True,
    )
    return splitter.split_documents(docs)  # list[Document], each a chunk


async def ingest(chunks) -> None:
    async with SessionLocal() as db:
        for i, chunk in enumerate(chunks, 1):
            vector = await embed(chunk.page_content)
            db.add(
                Document(
                    content=chunk.page_content,
                    source=chunk.metadata["source"],
                    embedding=vector,
                )
            )
            print(f"embedded {i}/{len(chunks)}")
            await asyncio.sleep(2)  # pace to stay under the per-minute limit
        await db.commit()
    print(f"Stored {len(chunks)} chunks")


if __name__ == "__main__":
    chunks = load_and_chunk()
    asyncio.run(ingest(chunks))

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
