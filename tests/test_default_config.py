import yaml

from labelme.config import get_config, get_default_config


def test_default_config_saves_once(tmp_path, monkeypatch):
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, str(tmp_path))
    saved = tmp_path / ".labelmerc"
    defaults = get_default_config()
    assert defaults == get_config()
    assert yaml.safe_load(saved.read_text(encoding="utf-8")) == defaults
    saved.write_text("labels: [edited]", encoding="utf-8")
    assert get_default_config() == defaults
    assert saved.read_text(encoding="utf-8") == "labels: [edited]"
