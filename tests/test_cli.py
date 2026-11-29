"""Тесты командной строки (офлайн, без обращения к LLM)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import cli

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "tz_flow_raw.md"


def run(argv, capsys):
    code = cli.main([str(a) for a in argv])
    return code, capsys.readouterr()


def test_markdown_report_goes_to_stdout(capsys):
    code, out = run([EXAMPLE, "--offline", "--quiet"], capsys)
    assert code == 0
    assert out.out.strip()
    assert out.err == ""


def test_json_format_is_valid_json(capsys):
    code, out = run([EXAMPLE, "--offline", "--quiet", "--format", "json"], capsys)
    assert code == 0
    assert json.loads(out.out)["findings"]


def test_status_goes_to_stderr_not_stdout(capsys):
    code, out = run([EXAMPLE, "--offline", "--format", "json"], capsys)
    assert code == 0
    json.loads(out.out)
    assert "[i] Режим анализа" in out.err


def test_report_is_saved_and_missing_folder_is_created(tmp_path, capsys):
    target = tmp_path / "new_dir" / "review.html"
    code, out = run([EXAMPLE, "--offline", "--quiet", "--format", "html", "--out", target], capsys)
    assert code == 0
    assert out.out == ""
    assert "<!doctype html" in target.read_text(encoding="utf-8").lower()


def test_missing_file_returns_error_code(tmp_path, capsys):
    code, out = run([tmp_path / "nope.md", "--offline"], capsys)
    assert code == 2
    assert "Ошибка" in out.err


def test_unknown_format_is_rejected():
    with pytest.raises(SystemExit) as exc:
        cli.main([str(EXAMPLE), "--format", "pdf"])
    assert exc.value.code == 2
