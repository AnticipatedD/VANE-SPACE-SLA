#!/usr/bin/env python3
"""Test Suite for VANE-SPACE-SLA - Voice Agents Module."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[1]
_EXT_DIR = _REPO_ROOT / "extensions-core"
for _path in (str(_REPO_ROOT), str(_EXT_DIR)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from voice_orchestrator import VoiceOrchestratorNode  # noqa: E402
import voice_agents  # noqa: E402
from voice_agents import VoiceDuplexStreamOrchestrator  # noqa: E402


def test_voice_orchestrator_node_allocation() -> None:
    """Asserts that stateful allocations cleanly handle variable load constraints."""
    node = VoiceOrchestratorNode(node_id="test-node-01", capacity=2)

    res1 = node.allocate_channel("session-alpha", {"priority": "high"})
    res2 = node.allocate_channel("session-beta", {"priority": "low"})
    res3 = node.allocate_channel("session-gamma", {})

    assert res1 is True
    assert res2 is True
    assert res3 is False
    assert len(node.active_channels) == 2


def test_voice_duplex_stream_supports_deterministic_local_randomness(monkeypatch) -> None:
    """Ensures seeded execution is reproducible without altering global random state."""
    monkeypatch.setattr(voice_agents.time, "sleep", lambda _seconds: None)
    random.seed(1234)
    expected_next_random = random.random()
    random.seed(1234)

    orchestrator = VoiceDuplexStreamOrchestrator(enable_speech=False)
    first = orchestrator.execute_as_agent_mode(frame_count=2, seed=17)
    second = orchestrator.execute_as_agent_mode(frame_count=2, seed=17)

    assert first == second
    assert len(first) == 2
    assert random.random() == expected_next_random


def test_voice_duplex_stream_handles_zero_frames(monkeypatch) -> None:
    """Ensures frame_count=0 returns an empty audit map without sleeping."""
    sleep_calls = 0

    def _fake_sleep(_seconds: float) -> None:
        nonlocal sleep_calls
        sleep_calls += 1

    monkeypatch.setattr(voice_agents.time, "sleep", _fake_sleep)
    orchestrator = VoiceDuplexStreamOrchestrator(enable_speech=False)

    result = orchestrator.execute_as_agent_mode(frame_count=0, seed=42)

    assert result == {}
    assert sleep_calls == 0


def test_voice_duplex_stream_rejects_negative_frame_count() -> None:
    """Ensures negative frame_count values are rejected cleanly."""
    orchestrator = VoiceDuplexStreamOrchestrator(enable_speech=False)

    with pytest.raises(ValueError, match="frame_count"):
        orchestrator.execute_as_agent_mode(frame_count=-1)


def test_voice_duplex_stream_report_accepts_metrics_alias_and_defaults() -> None:
    """Verifies report payload schema defaults, metrics alias, and run_metrics precedence."""
    orchestrator = VoiceDuplexStreamOrchestrator(enable_speech=False)

    default_report = json.loads(orchestrator.generate_bob_report_payload())
    assert default_report["execution_summary"] == {}
    assert default_report["verification_status"] == "COMPLETED"
    assert default_report["session_id"].startswith("SLA-VOICE-AUDIT-")

    alias_report = json.loads(
        orchestrator.generate_bob_report_payload(metrics={"frames": 2}, status="PASS")
    )
    assert alias_report["execution_summary"] == {"frames": 2}
    assert alias_report["verification_status"] == "PASS"

    precedence_report = json.loads(
        orchestrator.generate_bob_report_payload(
            run_metrics={"frames": 5},
            metrics={"frames": 1},
            status="VERIFIED",
        )
    )
    assert precedence_report["execution_summary"] == {"frames": 5}
    assert precedence_report["verification_status"] == "VERIFIED"


def test_voice_duplex_stream_runs_without_speech(monkeypatch) -> None:
    """Ensures text-only mode operates cleanly when speech synthesis is disabled."""
    monkeypatch.setattr(voice_agents.time, "sleep", lambda _seconds: None)
    orchestrator = VoiceDuplexStreamOrchestrator(enable_speech=False)

    orchestrator.speak("text-only fallback")

    assert orchestrator.enable_speech is False
    assert orchestrator.engine is None
