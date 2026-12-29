
from pathlib import Path
from unittest.mock import MagicMock, patch

from src import rag_policy


def test_chargeback_policy_doc_exists_and_not_empty():
    policy_path = Path("docs/chargeback_policy.txt")
    assert policy_path.exists(), "docs/chargeback_policy.txt missing hai"
    content = policy_path.read_text(encoding="utf-8").strip()
    assert len(content) > 50, "chargeback_policy.txt bahut chhota/khaali hai"


def test_ask_policy_uses_groq_client_mock(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "gsk_test_dummy_key")

    mock_response = MagicMock()
    mock_response.choices = [MagicMock(message=MagicMock(content="Hold payouts and review."))]

    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = mock_response

    with patch.object(rag_policy, "Groq", return_value=mock_client):
        result = rag_policy.ask_policy("High risk merchant action?")

    assert "Hold payouts" in result
    mock_client.chat.completions.create.assert_called_once()

