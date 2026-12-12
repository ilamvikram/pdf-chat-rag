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

FULL_CONTEXT_LIMIT = 20  # chunks; small docs are sent to the LLM whole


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


def reset_index():
    """Delete all stored chunks so the next upload starts clean."""
    global collection
    chroma.delete_collection("pdf_chunks")
    collection = chroma.get_or_create_collection("pdf_chunks")


def ingest(pdf_path):
    name = os.path.basename(pdf_path)
    ids, docs, metas = [], [], []
    for page_no, text in extract_pages(pdf_path):
        for j, chunk in enumerate(chunk_text(text)):
            ids.append(f"{name}-p{page_no}-c{j}")
            docs.append(chunk)
            metas.append({"source": name, "page": page_no, "chunk": j})

    if not docs:
        return 0

    embeddings = embedder.encode(docs).tolist()
    collection.upsert(ids=ids, documents=docs, metadatas=metas, embeddings=embeddings)
    return len(docs)


def get_context(question, top_k=8):
    """Small docs: return every chunk in order. Big docs: similarity search."""
    if collection.count() <= FULL_CONTEXT_LIMIT:
        data = collection.get(include=["documents", "metadatas"])
        items = sorted(
            zip(data["documents"], data["metadatas"]),
            key=lambda x: (x[1]["page"], x[1].get("chunk", 0)),
        )
        return [c for c, _ in items], [m for _, m in items]

    q_emb = embedder.encode([question]).tolist()
    res = collection.query(query_embeddings=q_emb, n_results=top_k)
    return res["documents"][0], res["metadatas"][0]


def ask(question):
    chunks, metas = get_context(question)

    context = "\n\n".join(f"[{m['source']}, page {m['page']}]\n{c}" for c, m in zip(chunks, metas))

    prompt = f"""You are a helpful assistant answering questions about a document.
Use ONLY the context below. If the answer is not in the context, reply exactly: I couldn't find this in the document.

How to write the answer:
- Write like a thoughtful person explaining in a chat: natural, flowing sentences in short paragraphs.
- Start directly with the answer. Never start with phrases like "Based on the context", "Here is a summary", or "According to the document".
- Prefer prose. Use a bullet list only when listing three or more parallel items (like skills), and keep each bullet to a single short line.
- Do not use bold text. Do not use headings. Do not put bold labels at the start of bullets.
- Never nest bullets.
- Maximum 120 words unless the user asks for detail.
- Keep it concise. Do not mention page numbers, file names, or sources.

Context:
{context}

Question: {question}"""

    response = client.models.generate_content(model=MODEL, contents=prompt)
    answer = response.text

    # Unique (file, page) sources only; none if the answer wasn't found
    sources = []
    if "couldn't find" not in answer.lower():
        seen = set()
        for c, m in zip(chunks, metas):
            key = (m["source"], m["page"])
            if key in seen:
                continue
            seen.add(key)
            sources.append({"source": m["source"], "page": m["page"], "text": c[:200]})

    return {"answer": answer, "sources": sources}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print('Usage:\n  python rag.py ingest docs/file.pdf\n  python rag.py ask "your question"')
        sys.exit(1)

    command = sys.argv[1]
    if command == "ingest":
        reset_index()
        print(f"Ingested {ingest(sys.argv[2])} chunks")
    elif command == "ask":
        print(ask(sys.argv[2])["answer"])