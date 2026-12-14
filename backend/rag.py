import os
import sys
import json
import usage
import numpy as np
from pypdf import PdfReader
from google import genai
from google.genai import errors, types
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = genai.Client()  # .env la irundhu GEMINI_API_KEY edukkum
MODEL = "gemini-3.5-flash"
GROQ_MODEL = "openai/gpt-oss-20b"  # Gemini fail aana backup
EMBED_MODEL = "gemini-embedding-001"
EMBED_DIM = 768

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_FILE = os.path.join(BASE_DIR, "index.json")

FULL_CONTEXT_LIMIT = 20  # chunks; small docs are sent to the LLM whole (no embeddings needed)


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


def embed_texts(texts, task_type):
    """Gemini embeddings, 50 texts per request."""
    vectors = []
    for i in range(0, len(texts), 50):
        result = client.models.embed_content(
            model=EMBED_MODEL,
            contents=texts[i:i + 50],
            config=types.EmbedContentConfig(task_type=task_type, output_dimensionality=EMBED_DIM),
        )
        vectors.extend(e.values for e in result.embeddings)
    return vectors


def _save(chunks, metas, embeddings):
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump({"chunks": chunks, "metas": metas, "embeddings": embeddings}, f)


def _load():
    if not os.path.exists(INDEX_FILE):
        return [], [], None
    with open(INDEX_FILE, encoding="utf-8") as f:
        d = json.load(f)
    return d["chunks"], d["metas"], d["embeddings"]


def reset_index():
    """Delete the stored index so the next upload starts clean."""
    if os.path.exists(INDEX_FILE):
        os.remove(INDEX_FILE)


def count():
    return len(_load()[0])


def ingest(pdf_path):
    name = os.path.basename(pdf_path)
    chunks, metas = [], []
    for page_no, text in extract_pages(pdf_path):
        for j, chunk in enumerate(chunk_text(text)):
            chunks.append(chunk)
            metas.append({"source": name, "page": page_no, "chunk": j})

    if not chunks:
        return 0

    # Small docs don't need embeddings (we send every chunk to the LLM)
    embeddings = embed_texts(chunks, "RETRIEVAL_DOCUMENT") if len(chunks) > FULL_CONTEXT_LIMIT else None
    _save(chunks, metas, embeddings)
    return len(chunks)


def get_context(question, top_k=8):
    """Small docs: every chunk in order. Big docs: cosine-similarity search."""
    chunks, metas, embeddings = _load()
    if not chunks or embeddings is None:
        return chunks, metas

    q = np.array(embed_texts([question], "RETRIEVAL_QUERY")[0])
    m = np.array(embeddings)
    q = q / np.linalg.norm(q)
    m = m / np.linalg.norm(m, axis=1, keepdims=True)
    scores = m @ q

    top = sorted(np.argsort(scores)[::-1][:top_k])  # keep reading order
    return [chunks[i] for i in top], [metas[i] for i in top]


def generate(prompt):
    """Limit irukkum varai Gemini; illana / fail aana Groq."""
    if usage.get_usage()["remaining"] > 0:
        try:
            text = client.models.generate_content(model=MODEL, contents=prompt).text
            usage.add_usage("gemini")
            return text
        except errors.APIError as e:
            print("Gemini failed, trying Groq:", e)

    result = Groq().chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
    )
    usage.add_usage("groq")
    return result.choices[0].message.content


def ask(question):
    chunks, metas = get_context(question)
    if not chunks:
        return {"answer": "Please upload a PDF first.", "sources": []}

    context = "\n\n".join(f"[{m['source']}, page {m['page']}]\n{c}" for c, m in zip(chunks, metas))

    prompt = f"""You are a helpful assistant answering questions about a document.
Use ONLY the context below for facts. Requests to summarize, retell, explain or translate the document are always allowed, even if the context does not contain that language.
If the user asks for a language (for example "tamil la kudu"), write the whole answer in that language, using its own script.
Only if a factual question cannot be answered from the context, reply exactly: I couldn't find this in the document.

How to write the answer:
- Write like a thoughtful person explaining in a chat: natural, flowing sentences in short paragraphs.
- Start directly with the answer. Never start with phrases like "Based on the context", "Here is a summary", or "According to the document".
- Prefer prose. Use a bullet list only when listing three or more parallel items (like skills), and keep each bullet to a single short line.
- Do not use bold text. Do not use headings. Do not put bold labels at the start of bullets.
- Never nest bullets.
- Reply in the same language and style as the question (Tamil script, Tanglish, or English), even if the document is in another language.
- Maximum 120 words unless the user asks for detail.
- Keep it concise. Do not mention page numbers, file names, or sources.

Context:
{context}

Question: {question}"""

    answer = generate(prompt)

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
        print('Usage:\n  python rag.py ingest path/to/file.pdf\n  python rag.py ask "your question"')
        sys.exit(1)

    command = sys.argv[1]
    if command == "ingest":
        reset_index()
        print(f"Ingested {ingest(sys.argv[2])} chunks")
    elif command == "ask":
        print(ask(sys.argv[2])["answer"])