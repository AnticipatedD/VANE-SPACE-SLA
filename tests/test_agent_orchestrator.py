import pytest
from pydantic import ValidationError
from unittest.mock import MagicMock

from src.agent_orchestrator import OrchestratorRequest, run_agent_orchestrator


def test_agent_orchestrator_offline(mocker):
    """Verifies two-phase streaming execution and output handoff without live API calls."""
    mock_client = MagicMock()
    phase1_chunk = MagicMock()
    phase1_chunk.text = "Deterministic Zero-Trust Plan"
    phase2_chunk = MagicMock()
    phase2_chunk.text = "Security Audit Verified"

    mock_client.models.generate_content_stream.side_effect = [
        [phase1_chunk],
        [phase2_chunk],
    ]

    client_cls = mocker.patch("src.agent_orchestrator.genai.Client", return_value=mock_client)

    try:
        run_agent_orchestrator(
            "  Validate zero-trust telemetry pipeline  ",
            model="gemini-2.5-flash",
        )
    except SystemExit:
        pytest.fail("Orchestrator exited unexpectedly")

    client_cls.assert_called_once()
    assert mock_client.models.generate_content_stream.call_count == 2

    first_call = mock_client.models.generate_content_stream.call_args_list[0]
    second_call = mock_client.models.generate_content_stream.call_args_list[1]

    assert first_call.kwargs["model"] == "gemini-2.5-flash"
    assert "Validate zero-trust telemetry pipeline" in first_call.kwargs["contents"]

    assert second_call.kwargs["model"] == "gemini-2.5-flash"
    assert "Deterministic Zero-Trust Plan" in second_call.kwargs["contents"]


def test_agent_orchestrator_handles_empty_chunks(mocker):
    """Ensures empty or None text chunks in a stream do not break execution."""
    mock_client = MagicMock()
    empty_chunk = MagicMock()
    empty_chunk.text = None
    blank_chunk = MagicMock()
    blank_chunk.text = ""
    mock_client.models.generate_content_stream.return_value = [empty_chunk, blank_chunk]

    mocker.patch("src.agent_orchestrator.genai.Client", return_value=mock_client)

    run_agent_orchestrator("Audit empty stream chunk handling", model="gemini-2.5-flash")
    assert mock_client.models.generate_content_stream.call_count == 2


def test_orchestrator_request_rejects_invalid_inputs():
    """Verifies Pydantic boundary guards for task descriptions and model identifiers."""
    with pytest.raises(ValidationError):
        OrchestratorRequest(task_description="   ", model="gemini-2.5-flash")

    with pytest.raises(ValidationError):
        OrchestratorRequest(task_description="Valid task", model="invalid model with spaces!")
