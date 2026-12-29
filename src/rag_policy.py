import os
from pathlib import Path
from groq import Groq


DEFAULT_POLICY_PATH = Path(__file__).resolve().parent.parent / "docs" / "chargeback_policy.txt"
FALLBACK_MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "qwen/qwen3-32b",
]


def load_policy_chunks(policy_path: Path = DEFAULT_POLICY_PATH, chunk_size: int = 800) -> list[str]:
    """Policy document ko read karke chhote chunks mein todta hai."""
    if not policy_path.exists():
        return []
    text = policy_path.read_text(encoding="utf-8", errors="ignore").strip()
    if not text:
        return []

    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = f"{current}\n\n{para}" if current else para
        else:
            if current:
                chunks.append(current)
            current = para
    if current:
        chunks.append(current)
    return chunks


def retrieve_relevant_chunks(query: str, chunks: list[str], top_k: int = 2) -> list[str]:
    """Keyword overlap ke basis par sabse relevant policy chunks return karta hai."""
    if not chunks:
        return []

    query_terms = {w.lower().strip(".,?!:;()[]{}\"'") for w in query.split() if len(w) > 2}
    scored: list[tuple[int, str]] = []
    for chunk in chunks:
        chunk_lower = chunk.lower()
        score = sum(1 for term in query_terms if term in chunk_lower)
        scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    matched = [chunk for score, chunk in scored[:top_k] if score > 0]
    return matched or chunks[:top_k]


def ask_policy(
    question: str,
    chunks: list[str] | None = None,
    model: str = "llama-3.3-70b-versatile",
) -> str:
    """Policy context ke basis par Groq LLM se grounded answer nikalta hai."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return "GROQ_API_KEY set nahi hai. Streamlit Secrets ya .env check karo."

    policy_chunks = chunks if chunks is not None else load_policy_chunks()
    relevant = retrieve_relevant_chunks(question, policy_chunks, top_k=2)
    context = "\n\n---\n\n".join(relevant) if relevant else "No policy document chunks found."

    client = Groq(api_key=api_key)

    messages = [
        {
            "role": "system",
            "content": (
                "You are a FinTech Chargeback Policy Assistant. "
                "Answer strictly using the provided policy context. "
                "Keep the response concise and structured. "
                "If the answer is not in the policy, say: "
                "'Policy document mein yeh data nahi mila.'"
            ),
        },
        {
            "role": "user",
            "content": f"Policy Context:\n{context}\n\nQuestion:\n{question}",
        },
    ]

    models_to_try = [model] + [m for m in FALLBACK_MODELS if m != model]
    last_error = ""

    for current_model in models_to_try:
        try:
            response = client.chat.completions.create(
                model=current_model,
                temperature=0.1,
                max_tokens=512,
                messages=messages,
            )
            return (response.choices[0].message.content or "").strip()
        except Exception as exc:
            last_error = str(exc)
            lower = last_error.lower()
            if (
                "404" in lower
                or "model_not_found" in lower
                or "429" in lower
                or "rate_limit" in lower
            ):
                continue
            return f"RAG error: {last_error}"

    return f"RAG error: {last_error}"
