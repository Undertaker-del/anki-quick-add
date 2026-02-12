import json
import os

DEFAULT_CONFIG = {
    "hotkey": "ctrl+shift+a",
    "deck_name": "Default",
    "model_name": "Basic",
    "tags": ["anki_quick_add"],
    "anki_connect_url": "http://localhost:8765",
    "window_opacity": 0.95,
    "window_position": None,
    "always_on_top": True,
}


def _validate(data: dict) -> dict:
    """不正な設定値をデフォルトに戻す"""
    opacity = data.get("window_opacity")
    if not isinstance(opacity, (int, float)) or not (0.1 <= opacity <= 1.0):
        data["window_opacity"] = DEFAULT_CONFIG["window_opacity"]

    if not isinstance(data.get("always_on_top"), bool):
        data["always_on_top"] = DEFAULT_CONFIG["always_on_top"]

    if not isinstance(data.get("tags"), list):
        data["tags"] = DEFAULT_CONFIG["tags"]

    if not isinstance(data.get("hotkey"), str) or not data["hotkey"]:
        data["hotkey"] = DEFAULT_CONFIG["hotkey"]

    url = data.get("anki_connect_url", "")
    if not isinstance(url, str) or not url.startswith("http"):
        data["anki_connect_url"] = DEFAULT_CONFIG["anki_connect_url"]

    return data


class Config:
    def __init__(self, config_path: str):
        self.config_path = config_path
        self.data: dict = {}
        self.load()

    def load(self) -> None:
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except (json.JSONDecodeError, OSError):
                self.data = {}

        if not isinstance(self.data, dict):
            self.data = {}

        # デフォルト値で欠損キーを補完
        for key, value in DEFAULT_CONFIG.items():
            if key not in self.data:
                self.data[key] = value

        self.data = _validate(self.data)
        self.save()

    def save(self) -> None:
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
        except OSError:
            pass

    def get(self, key: str, default=None):
        return self.data.get(key, default)

    def set(self, key: str, value) -> None:
        self.data[key] = value
        self.save()
