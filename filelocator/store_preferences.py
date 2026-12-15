"""Persist only display preferences for the Windows Store desktop."""
import json
import os
from tempfile import NamedTemporaryFile

from .cache import _guard_path, _windows_data
from .distribution import PACKAGE_CACHE_NAMESPACE

DEFAULT = ("en", "system")
LANGUAGES = ("en", "fr", "ar")
THEMES = ("light", "dark", "system")


def preferences_path():
    return _windows_data() / PACKAGE_CACHE_NAMESPACE / "display.json"


def load_preferences(path=None):
    path = preferences_path() if path is None else path
    try:
        _guard_path(path)
        with path.open("rb") as source:
            values = json.loads(source.read(1025))
        if isinstance(values, dict) and values.get("language") in LANGUAGES and values.get("theme") in THEMES:
            return values["language"], values["theme"]
    except (OSError, ValueError):
        pass
    return DEFAULT


def save_preferences(language, theme, path=None):
    if language not in LANGUAGES or theme not in THEMES:
        raise ValueError("Invalid display preferences")
    path = preferences_path() if path is None else path
    _guard_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False) as output:
        staged = path.with_name(os.path.basename(output.name))
        try:
            json.dump({"language": language, "theme": theme}, output)
        except (OSError, ValueError):
            output.close()
            staged.unlink(missing_ok=True)
            raise
    try:
        os.replace(staged, path)
    finally:
        staged.unlink(missing_ok=True)
