import os
from pathlib import Path
from groq import Groq

DEFAULT_POLICY_PATH = Path(__file__).resolve().parent.parent / "docs" / "chargeback_policy.txt"
PREFERRED_MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "gemma2-9b-it",
]


def load_policy_chunks(policy_path: Path = DEFAULT_POLICY_PATH, chunk_size: int = 800) -> list[str]:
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


def _get_live_models(client: Groq) -> list[str]:
    try:
        resp = client.models.list()
        ids = [m.id for m in getattr(resp, "data", []) if getattr(m, "id", None)]
        chat_models = [
            m for m in ids
            if not any(k in m.lower() for k in ("whisper", "embed", "guard", "tts", "orpheus"))
        ]
        ordered = [m for m in PREFERRED_MODELS if m in chat_models]
        for m in chat_models:
            if m not in ordered:
                ordered.append(m)
        return ordered[:5]
    except Exception:
        return PREFERRED_MODELS


def _offline_guidance(question: str, relevant: list[str], note: str) -> str:
    excerpt = "\n\n".join(relevant) if relevant else "Policy document chunk nahi mila."
    return (
        f"Offline Policy Guidance (Groq temporary fallback: {note})\n\n"
        f"Relevant Policy Context:\n{excerpt}\n\n"
        f"Question: {question}"
    )


def ask_policy(
    question: str,
    chunks: list[str] | None = None,
    model: str | None = None,
) -> str:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return "GROQ_API_KEY missing hai. Streamlit Secrets check karo."

    policy_chunks = chunks if chunks is not None else load_policy_chunks()
    relevant = retrieve_relevant_chunks(question, policy_chunks, top_k=2)
    context = "\n\n---\n\n".join(relevant) if relevant else "No policy chunks available."

    client = Groq(api_key=api_key)
    candidates: list[str] = []
    if model and "qwen" not in model.lower():
        candidates.append(model)
    for m in _get_live_models(client):
        if m not in candidates:
            candidates.append(m)

    messages = [
        {
            "role": "system",
            "content": (
                "You are a FinTech Chargeback Policy Assistant. "
                "Answer strictly from the policy context in short bullet points. "
                "If missing, say: 'Policy document mein yeh data nahi mila.'"
            ),
        },
        {
            "role": "user",
            "content": f"Policy Context:\n{context}\n\nQuestion:\n{question}",
        },
    ]

    last_err = "No Groq model available"
    for m in candidates:
        try:
            res = client.chat.completions.create(
                model=m,
                temperature=0.1,
                max_tokens=512,
                messages=messages,
            )
            out = (res.choices[0].message.content or "").strip()
            if out:
                return out
        except Exception as exc:
            last_err = str(exc)
            continue

    return _offline_guidance(question, relevant, last_err)
