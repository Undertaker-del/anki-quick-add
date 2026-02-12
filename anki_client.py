import json
import urllib.request
import urllib.error
from urllib.parse import urlparse


class AnkiConnectError(Exception):
    pass


class AnkiClient:
    ALLOWED_HOSTS = {"localhost", "127.0.0.1", "::1"}

    def __init__(self, url: str = "http://localhost:8765"):
        parsed = urlparse(url)
        if parsed.hostname not in self.ALLOWED_HOSTS:
            raise ValueError(
                f"安全のため localhost 以外への接続は許可されていません: {url}"
            )
        self.url = url

    def _request(self, action: str, **params) -> dict:
        payload = json.dumps({
            "action": action,
            "version": 6,
            "params": params,
        }).encode("utf-8")
        req = urllib.request.Request(
            self.url,
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                result = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError:
            raise AnkiConnectError(
                "Ankiが起動していないか、AnkiConnectが無効です。"
            )
        except json.JSONDecodeError:
            raise AnkiConnectError("AnkiConnectから不正なレスポンスを受信しました。")
        except Exception as e:
            raise AnkiConnectError(f"接続エラー: {e}")

        if not isinstance(result, dict):
            raise AnkiConnectError("AnkiConnectから不正なレスポンスを受信しました。")
        if result.get("error"):
            raise AnkiConnectError(result["error"])
        return result

    def is_available(self) -> bool:
        try:
            self._request("version")
            return True
        except (AnkiConnectError, ValueError):
            return False

    def get_deck_names(self) -> list[str]:
        result = self._request("deckNames")
        return result.get("result", [])

    def get_model_names(self) -> list[str]:
        result = self._request("modelNames")
        return result.get("result", [])

    def add_note(
        self,
        deck_name: str,
        model_name: str,
        front: str,
        back: str,
        tags: list[str],
    ) -> int | None:
        result = self._request(
            "addNote",
            note={
                "deckName": deck_name,
                "modelName": model_name,
                "fields": {"Front": front, "Back": back},
                "tags": tags,
                "options": {"allowDuplicate": False},
            },
        )
        note_id = result.get("result")
        if note_id is None:
            raise AnkiConnectError("同じ内容のカードが既に存在します。")
        return note_id
