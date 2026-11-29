"""Выбор провайдера и модели по настройкам (без обращения к сети)."""

from __future__ import annotations

import pytest

from tz_reviewer.config import Settings

ENV_NAMES = [
    "TZR_PROVIDER", "TZR_MODEL", "TZR_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY",
    "OPENROUTER_API_KEY", "TZR_BASE_URL", "OPENAI_BASE_URL", "TZR_PER_SECTION",
]


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def make(**kwargs) -> Settings:
    settings = Settings()
    for key, value in kwargs.items():
        setattr(settings, key, value)
    return settings


def test_without_a_key_everything_is_offline():
    settings = make(provider="auto", api_key="")
    assert settings.resolve_provider() == "offline"
    assert settings.is_offline
    assert settings.resolve_model() == "offline"


def test_named_provider_without_key_falls_back_to_offline():
    assert make(provider="anthropic", api_key="").resolve_provider() == "offline"
    assert make(provider="openai", api_key="").resolve_provider() == "offline"


@pytest.mark.parametrize(
    "key, base_url, expected",
    [
        ("sk-ant-abc", "", "anthropic"),
        ("sk-proj-abc", "", "openai"),
        ("sk-or-abc", "", "openai"),
        ("anything", "http://localhost:11434/v1", "openai"),
        ("unknown-format", "", "anthropic"),
    ],
)
def test_auto_provider_follows_key_and_base_url(key, base_url, expected):
    assert make(provider="auto", api_key=key, base_url=base_url).resolve_provider() == expected


def test_unknown_provider_is_treated_as_auto():
    assert make(provider="gemini", api_key="sk-ant-abc").resolve_provider() == "anthropic"


def test_provider_name_is_case_insensitive():
    assert make(provider="OpenAI", api_key="k").resolve_provider() == "openai"


def test_explicit_model_wins_over_the_default():
    assert make(provider="openai", api_key="k", model="my-model").resolve_model() == "my-model"
    assert make(provider="openai", api_key="k").resolve_model() == "gpt-4o-mini"


def test_environment_variables_are_read_in_priority_order(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "from-openai")
    monkeypatch.setenv("TZR_API_KEY", "  from-tzr  ")
    assert Settings().api_key == "from-tzr"


def test_per_section_flag_comes_from_the_environment(monkeypatch):
    assert Settings().per_section is False
    monkeypatch.setenv("TZR_PER_SECTION", "yes")
    assert Settings().per_section is True


def test_describe_names_provider_and_model():
    assert make(provider="openai", api_key="k", model="m").describe() == "openai / m"
    assert "offline" in make(provider="offline").describe()
