import json

import pytest

from filelocator.store_preferences import DEFAULT, load_preferences, save_preferences


def test_only_display_preferences_round_trip(tmp_path):
    settings = tmp_path / "app-data" / "display.json"
    assert load_preferences(settings) == DEFAULT
    save_preferences("ar", "dark", settings)
    assert load_preferences(settings) == ("ar", "dark")
    assert json.loads(settings.read_text(encoding="utf-8")) == {"language": "ar", "theme": "dark"}
    with pytest.raises(ValueError, match="Invalid display"):
        save_preferences("other", "dark", settings)
    assert load_preferences(settings) == ("ar", "dark")
    settings.write_text("not json", encoding="utf-8")
    assert load_preferences(settings) == DEFAULT
