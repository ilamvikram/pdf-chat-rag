import os
import sys
import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from google import genai
from dotenv import load_dotenv

load_dotenv()

embedder = SentenceTransformer("all-MiniLM-L6-v2")
chroma = chromadb.PersistentClient(path="chroma_db")
collection = chroma.get_or_create_collection("pdf_chunks")
client = genai.Client()  # .env la irundhu GEMINI_API_KEY edukkum
MODEL = "gemini-3.5-flash"


def extract_pages(pdf_path):
    """PDF la irundhu (page_number, text) list return pannum."""
    reader = PdfReader(pdf_path)
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        if text.strip():
            pages.append((i, text))
    return pages


def chunk_text(text, size=800, overlap=150):
    """Text ah overlap oda small chunks ah split pannum."""
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return chunks


def ingest(pdf_path):
    name = os.path.basename(pdf_path)
    ids, docs, metas = [], [], []
    for page_no, text in extract_pages(pdf_path):
        for j, chunk in enumerate(chunk_text(text)):
            ids.append(f"{name}-p{page_no}-c{j}")
            docs.append(chunk)
            metas.append({"source": name, "page": page_no})

    if not docs:
        return 0

    embeddings = embedder.encode(docs).tolist()
    collection.upsert(ids=ids, documents=docs, metadatas=metas, embeddings=embeddings)
    return len(docs)

def ask(question, top_k=4):
    q_emb = embedder.encode([question]).tolist()
    res = collection.query(query_embeddings=q_emb, n_results=top_k)

    chunks = res["documents"][0]
    metas = res["metadatas"][0]

    context = "\n\n".join(
        f"[Source: {m['source']}, page {m['page']}]\n{c}"
        for c, m in zip(chunks, metas)
    )

    prompt = f"""Answer the question using ONLY the context below.
If the answer is not in the context, say "I couldn't find this in the document."
Mention the page numbers you used.

Context:
{context}

Question: {question}"""

    response = client.models.generate_content(model=MODEL, contents=prompt)

    sources = [
        {"source": m["source"], "page": m["page"], "text": c[:200]}
        for c, m in zip(chunks, metas)
    ]
    return {"answer": response.text, "sources": sources}
    
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print('Usage:\n  python rag.py ingest docs/file.pdf\n  python rag.py ask "your question"')
        sys.exit(1)

    command = sys.argv[1]
    if command == "ingest":
        print(f"Ingested {ingest(sys.argv[2])} chunks")
    elif command == "ask":
        print(ask(sys.argv[2])["answer"])