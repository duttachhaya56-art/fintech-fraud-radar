import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

POLICY_PATH = Path(__file__).resolve().parent.parent / "docs" / "chargeback_policy.txt"


def load_policy_chunks(chunk_size: int = 500, overlap: int = 80) -> list[str]:
    """docs/chargeback_policy.txt ko load karke overlapping chunks banata hai."""
    text = POLICY_PATH.read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"Policy file khaali hai: {POLICY_PATH}")

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end].strip())
        start += chunk_size - overlap
    return chunks


def retrieve_relevant_chunks(query: str, chunks: list[str], top_k: int = 3) -> list[str]:
    """Simple keyword overlap se top_k relevant policy chunks nikalta hai."""
    query_words = set(query.lower().split())
    scored = []
    for chunk in chunks:
        chunk_words = set(chunk.lower().split())
        score = len(query_words & chunk_words)
        scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [chunk for score, chunk in scored[:top_k] if score > 0] or chunks[:top_k]


def ask_policy(question: str, model: str = "qwen/qwen3.8-27b") -> str:
    """Policy context ke basis par Groq LLM se grounded answer nikalta hai."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY .env file mein missing hai.")

    chunks = load_policy_chunks()
    relevant = retrieve_relevant_chunks(question, chunks)
    context = "\n\n---\n\n".join(relevant)

    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        temperature=0.1,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a FinTech Chargeback Policy Assistant. "
                    "Answer strictly using the provided policy context. "
                    "If the answer is not in the policy, say: 'Policy document mein yeh detail nahi mili.'"
                ),
            },
            {
                "role": "user",
                "content": f"Policy Context:\n{context}\n\nQuestion:\n{question}",
            },
        ],
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    sample_q = "High chargeback rate wale merchant par kya action lena chahiye?"
    print("Q:", sample_q)
    print("\nA:", ask_policy(sample_q))
