"""Tests for the media pipeline's optional MoviePy dependency fallback."""

import importlib.util

import compile_vane_space_videos


def test_media_pipeline_falls_back_when_moviepy_is_unavailable(monkeypatch):
    """Ensures assembly returns False when MoviePy spec is absent."""
    queried_specs: list[str] = []

    def _missing_spec(name: str):
        queried_specs.append(name)
        return None

    monkeypatch.setattr(importlib.util, "find_spec", _missing_spec)

    assert compile_vane_space_videos.assemble_submission_video() is False
    assert "moviepy" in queried_specs


def test_media_pipeline_accepts_detected_moviepy_dependency(monkeypatch):
    """Ensures assembly proceeds when MoviePy spec is available."""
    queried_specs: list[str] = []

    def _present_spec(name: str):
        queried_specs.append(name)
        return object()

    monkeypatch.setattr(importlib.util, "find_spec", _present_spec)

    assert compile_vane_space_videos.assemble_submission_video() is True
    assert "moviepy" in queried_specs
