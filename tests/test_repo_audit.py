from pathlib import Path
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from src.repo_audit import audit_repository, build_audit_prompt, collect_python_files


def test_collect_python_files_ignores_dirs(tmp_path):
    """Verifies ignored directories such as .venv are skipped during collection."""
    src = tmp_path / "src"
    src.mkdir()
    (src / "valid.py").write_text("print('ok')", encoding="utf-8")

    venv = tmp_path / ".venv"
    venv.mkdir()
    (venv / "ignored.py").write_text("print('ignore')", encoding="utf-8")

    files = collect_python_files(src)
    assert len(files) == 1
    assert any("valid.py" in str(p) for p in files.keys())
    assert not any("ignored.py" in str(p) for p in files.keys())


def test_collect_python_files_max_size(tmp_path):
    """Verifies files exceeding MAX_FILE_BYTES are skipped cleanly."""
    src = tmp_path / "src"
    src.mkdir()
    huge_file = src / "huge.py"
    huge_file.write_text("x = 1\n" * 100_000, encoding="utf-8")

    files = collect_python_files(src)
    assert len(files) == 1
    assert "skipped" in files[huge_file].lower()


def test_collect_python_files_handles_decode_error(tmp_path):
    """Verifies invalid UTF-8 files record an error note instead of crashing."""
    src = tmp_path / "src"
    src.mkdir()
    bad_file = src / "broken.py"
    bad_file.write_bytes(b"\xff\xfe\x00\x00")

    files = collect_python_files(src)
    assert bad_file in files
    assert "Error reading file" in files[bad_file]


def test_build_audit_prompt():
    """Verifies prompt output contains file paths and source blocks."""
    dummy_files = {Path("src/main.py"): "print('test')"}
    prompt = build_audit_prompt(dummy_files)
    assert "src/main.py" in prompt
    assert "print('test')" in prompt


def test_audit_repository_skips_api_when_no_python_files(tmp_path, capsys, mocker):
    """Ensures empty directories exit early without calling genai.Client."""
    empty_dir = tmp_path / "empty_src"
    empty_dir.mkdir()
    client_cls = mocker.patch("src.repo_audit.genai.Client")

    audit_repository(empty_dir, model="gemini-2.5-flash")

    client_cls.assert_not_called()
    assert "No Python files found to audit." in capsys.readouterr().out


def test_audit_repository_rejects_missing_target_or_bad_model(tmp_path):
    """Ensures invalid target paths and malformed model names raise errors."""
    missing = tmp_path / "does_not_exist"
    with pytest.raises((FileNotFoundError, ValidationError)):
        audit_repository(missing, model="gemini-2.5-flash")

    existing = tmp_path / "src"
    existing.mkdir()
    with pytest.raises(ValidationError):
        audit_repository(existing, model="bad model identifier!")


def test_audit_repository_mocked(mocker, tmp_path):
    """Verifies mocked streaming audit execution against a valid Python file."""
    src = tmp_path / "src"
    src.mkdir()
    (src / "sample.py").write_text("print('hello')", encoding="utf-8")

    mock_client = MagicMock()
    mock_chunk = MagicMock()
    mock_chunk.text = "Audit Report Success"
    mock_client.models.generate_content_stream.return_value = [mock_chunk]

    mocker.patch("src.repo_audit.genai.Client", return_value=mock_client)
    mocker.patch("os.environ", {"GEMINI_API_KEY": "test-key"})

    audit_repository(src, model="gemini-2.5-flash")
    mock_client.models.generate_content_stream.assert_called_once()
