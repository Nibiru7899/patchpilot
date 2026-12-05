import os

import pytest

from patchpilot.config import Settings, load_dotenv

ENV_VARS = [
    "DEEPSEEK_API_KEY",
    "DEEPSEEK_BASE_URL",
    "PATCHPILOT_MODEL",
    "PATCHPILOT_TIMEOUT_S",
    "PATCHPILOT_MAX_RETRIES",
    "PATCHPILOT_MAX_OUTPUT_TOKENS",
    "PATCHPILOT_PRICE_IN_PER_M",
    "PATCHPILOT_PRICE_OUT_PER_M",
    "PP_TEST_A",
    "PP_TEST_B",
    "PP_TEST_C",
]


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in ENV_VARS:
        # setenv first so monkeypatch records the original state and restores it
        # even if load_dotenv() writes the variable directly into os.environ.
        monkeypatch.setenv(k, "placeholder")
        monkeypatch.delenv(k)


def test_defaults_without_env():
    s = Settings.from_env(dotenv=None)
    assert s.api_key is None
    assert s.base_url == "https://api.deepseek.com"
    assert s.model == "deepseek-chat"
    assert s.request_timeout_s == 120.0
    assert s.max_retries == 4
    assert s.max_output_tokens == 4096


def test_from_env_reads_variables(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-abc")
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "http://localhost:9999")
    monkeypatch.setenv("PATCHPILOT_MODEL", "deepseek-reasoner")
    monkeypatch.setenv("PATCHPILOT_TIMEOUT_S", "30.5")
    monkeypatch.setenv("PATCHPILOT_MAX_RETRIES", "7")
    monkeypatch.setenv("PATCHPILOT_MAX_OUTPUT_TOKENS", "1234")
    monkeypatch.setenv("PATCHPILOT_PRICE_IN_PER_M", "0.5")
    monkeypatch.setenv("PATCHPILOT_PRICE_OUT_PER_M", "2.0")
    s = Settings.from_env(dotenv=None)
    assert s.api_key == "sk-abc"
    assert s.base_url == "http://localhost:9999"
    assert s.model == "deepseek-reasoner"
    assert s.request_timeout_s == 30.5
    assert s.max_retries == 7
    assert s.max_output_tokens == 1234
    assert s.price_input_per_m == 0.5
    assert s.price_output_per_m == 2.0


def test_empty_api_key_becomes_none(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "")
    assert Settings.from_env(dotenv=None).api_key is None


def test_api_key_hidden_from_repr(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-secret-value")
    assert "sk-secret-value" not in repr(Settings.from_env(dotenv=None))


def test_load_dotenv_does_not_override_existing(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# comment line\n"
        "\n"
        "PP_TEST_A=from_file\n"
        'PP_TEST_B="quoted value"\n'
        "PP_TEST_C = 'single'\n"
        "not a valid line\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("PP_TEST_A", "from_env")
    load_dotenv(env_file)
    assert os.environ["PP_TEST_A"] == "from_env"
    assert os.environ["PP_TEST_B"] == "quoted value"
    assert os.environ["PP_TEST_C"] == "single"


def test_load_dotenv_missing_file_is_noop(tmp_path):
    load_dotenv(tmp_path / "does-not-exist.env")
    assert "PP_TEST_A" not in os.environ


def test_from_env_uses_dotenv_but_env_wins(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "DEEPSEEK_API_KEY=sk-from-file\nPATCHPILOT_MODEL=deepseek-reasoner\n", encoding="utf-8"
    )
    monkeypatch.setenv("PATCHPILOT_MODEL", "deepseek-chat")
    s = Settings.from_env(dotenv=env_file)
    assert s.api_key == "sk-from-file"
    assert s.model == "deepseek-chat"
