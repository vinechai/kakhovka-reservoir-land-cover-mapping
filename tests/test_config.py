# the earth engine project comes from the environment or .env, never from the code.

from src import config


def test_env_var_wins_over_dotenv(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("GEE_PROJECT=from-file\n")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setenv("GEE_PROJECT", "from-env")
    assert config._env("GEE_PROJECT") == "from-env"


def test_dotenv_is_read_and_quotes_dropped(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("# comment\nOTHER=x\nGEE_PROJECT = 'my-project'\n")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.delenv("GEE_PROJECT", raising=False)
    assert config._env("GEE_PROJECT") == "my-project"


def test_unset_means_none(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("GEE_PROJECT=\n")
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.delenv("GEE_PROJECT", raising=False)
    assert config._env("GEE_PROJECT") is None
