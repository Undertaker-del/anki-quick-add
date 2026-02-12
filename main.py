import sys
import os


def get_base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def main():
    base_dir = get_base_dir()
    config_path = os.path.join(base_dir, "config.json")

    from config import Config
    config = Config(config_path)

    from anki_client import AnkiClient
    anki_client = AnkiClient(config.get("anki_connect_url"))

    from hotkey_manager import HotkeyManager
    hotkey_manager = HotkeyManager()

    from gui import AnkiQuickAddApp
    app = AnkiQuickAddApp(config, anki_client, hotkey_manager)
    app.run()


if __name__ == "__main__":
    main()
