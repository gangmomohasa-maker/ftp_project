from paper_search.settings import Settings


def test_load_settings_example():
    settings = Settings.load("config/settings.example.json")

    assert settings.provider("openalex").enabled is True
    assert settings.provider("openalex").base_url == "https://api.openalex.org"
    assert settings.search["default_limit"] == 10
