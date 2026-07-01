"""
Lightweight tests that don't require live CockroachDB/Bedrock credentials --
mock the boundaries so `pytest` runs in CI without secrets.
"""
from unittest.mock import MagicMock, patch


@patch("app.memory.embed_text", return_value=[0.1] * 1024)
@patch("app.memory.get_cursor")
def test_log_visit_calls_insert_and_audit(mock_get_cursor, mock_embed):
    mock_cursor = MagicMock()
    mock_get_cursor.return_value.__enter__.return_value = mock_cursor

    from app.memory import log_visit

    visit_id = log_visit(
        session_id="test-session",
        patient_id="11111111-1111-1111-1111-111111111111",
        symptoms="fever and chills",
        notes="test note",
        triage_level="medium",
    )

    assert visit_id is not None
    assert mock_cursor.execute.call_count == 2  # insert visit + audit log
    mock_embed.assert_called_once()


@patch("app.memory.embed_text", return_value=[0.2] * 1024)
@patch("app.memory.get_cursor")
def test_find_similar_visits_returns_list(mock_get_cursor, mock_embed):
    mock_cursor = MagicMock()
    mock_cursor.fetchall.return_value = [("id-1", "pid-1", "fever", "note", "high", "2026-01-01", 0.05)]
    mock_cursor.description = [
        MagicMock(name="id"), MagicMock(name="patient_id"), MagicMock(name="symptoms"),
        MagicMock(name="notes"), MagicMock(name="triage_level"), MagicMock(name="visit_date"),
        MagicMock(name="distance"),
    ]
    for m, n in zip(mock_cursor.description, ["id", "patient_id", "symptoms", "notes", "triage_level", "visit_date", "distance"]):
        m.name = n
    mock_get_cursor.return_value.__enter__.return_value = mock_cursor

    from app.memory import find_similar_visits

    results = find_similar_visits("test-session", "fever and chills")
    assert isinstance(results, list)
    assert len(results) == 1
    assert results[0]["triage_level"] == "high"
