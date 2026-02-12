import keyboard


class HotkeyManager:
    def __init__(self):
        self._current_hotkey: str | None = None

    def register(self, hotkey_str: str, callback: callable) -> None:
        if self._current_hotkey:
            self.unregister()
        self._current_hotkey = hotkey_str
        keyboard.add_hotkey(hotkey_str, callback)

    def unregister(self) -> None:
        if self._current_hotkey:
            try:
                keyboard.remove_hotkey(self._current_hotkey)
            except (KeyError, ValueError):
                pass
            self._current_hotkey = None

    def cleanup(self) -> None:
        try:
            keyboard.unhook_all()
        except Exception:
            pass
