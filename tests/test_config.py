from fortunecode.config import Settings


def test_settings_sector_type_defaults_to_i(monkeypatch):
    monkeypatch.setenv("TUSHARE_TOKEN", "x")
    monkeypatch.delenv("SECTOR_TYPE", raising=False)

    settings = Settings.from_env()

    assert settings.sector_type == "I"


def test_settings_sector_type_uppercase_from_env(monkeypatch):
    monkeypatch.setenv("TUSHARE_TOKEN", "x")
    monkeypatch.setenv("SECTOR_TYPE", "n")

    settings = Settings.from_env()

    assert settings.sector_type == "N"
