import tkinter as tk
from tkinter import ttk
import threading

from config import Config
from anki_client import AnkiClient, AnkiConnectError
from hotkey_manager import HotkeyManager

MAX_INPUT_LENGTH = 5000


class AnkiQuickAddApp:
    WINDOW_WIDTH = 350
    WINDOW_HEIGHT = 300

    def __init__(self, config: Config, anki_client: AnkiClient, hotkey_manager: HotkeyManager):
        self.config = config
        self.anki_client = anki_client
        self.hotkey_manager = hotkey_manager
        self._status_clear_id: str | None = None
        self._adding = False

        self.root = tk.Tk()
        self.root.title("Anki Quick Add")
        self.root.geometry(f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}")
        self.root.attributes("-topmost", config.get("always_on_top", True))
        self.root.attributes("-alpha", config.get("window_opacity", 0.95))
        self.root.resizable(False, False)

        self._restore_window_position()
        self._build_ui()
        self._bind_shortcuts()
        self._register_hotkey()
        self._check_anki_connection()

    def _restore_window_position(self):
        pos = self.config.get("window_position")
        if pos and isinstance(pos, list) and len(pos) == 2:
            try:
                x, y = int(pos[0]), int(pos[1])
            except (ValueError, TypeError):
                return
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            if 0 <= x < sw and 0 <= y < sh:
                self.root.geometry(f"+{x}+{y}")

    def _build_ui(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # デッキ選択
        deck_frame = ttk.Frame(main_frame)
        deck_frame.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(deck_frame, text="デッキ:").pack(side=tk.LEFT)
        self.deck_var = tk.StringVar(value=self.config.get("deck_name", "Default"))
        self.deck_combo = ttk.Combobox(
            deck_frame, textvariable=self.deck_var, state="readonly", width=25
        )
        self.deck_combo.pack(side=tk.LEFT, padx=(8, 0), fill=tk.X, expand=True)

        # 問題 (Front)
        ttk.Label(main_frame, text="問題 (Front):").pack(anchor=tk.W)
        self.front_text = tk.Text(main_frame, height=3, wrap=tk.WORD, font=("", 10))
        self.front_text.pack(fill=tk.X, pady=(2, 8))

        # 解答 (Back)
        ttk.Label(main_frame, text="解答 (Back):").pack(anchor=tk.W)
        self.back_text = tk.Text(main_frame, height=3, wrap=tk.WORD, font=("", 10))
        self.back_text.pack(fill=tk.X, pady=(2, 8))

        # ボタン行
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 4))

        self.add_btn = ttk.Button(
            btn_frame, text="追加 (Ctrl+Enter)", command=self._add_card
        )
        self.add_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 4))

        clear_btn = ttk.Button(btn_frame, text="クリア", command=self._clear_inputs)
        clear_btn.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(4, 0))

        # ステータスバー
        self.status_var = tk.StringVar(value="")
        self.status_label = ttk.Label(
            main_frame, textvariable=self.status_var, anchor=tk.W
        )
        self.status_label.pack(fill=tk.X, pady=(4, 0))

    def _bind_shortcuts(self):
        self.root.bind("<Escape>", lambda e: self._hide_window())
        # Text ウィジェット内の Ctrl+Enter（改行挿入を抑制して送信）
        self.front_text.bind("<Control-Return>", self._on_ctrl_enter)
        self.back_text.bind("<Control-Return>", self._on_ctrl_enter)
        # Tab でフォーカス移動（タブ文字挿入を抑制）
        self.front_text.bind("<Tab>", self._focus_next)
        self.back_text.bind("<Tab>", self._focus_next)
        # Shift+Tab で逆方向
        self.front_text.bind("<Shift-Tab>", self._focus_prev)
        self.back_text.bind("<Shift-Tab>", self._focus_prev)

    def _on_ctrl_enter(self, event):
        self._add_card()
        return "break"

    def _focus_next(self, event):
        event.widget.tk_focusNext().focus_set()
        return "break"

    def _focus_prev(self, event):
        event.widget.tk_focusPrev().focus_set()
        return "break"

    def _register_hotkey(self):
        hotkey_str = self.config.get("hotkey", "ctrl+shift+a")
        self.hotkey_manager.register(
            hotkey_str,
            lambda: self.root.after(0, self._toggle_window),
        )

    def _toggle_window(self):
        if self.root.state() == "withdrawn":
            self.root.deiconify()
            self.root.focus_force()
            self.front_text.focus_set()
        else:
            self.root.withdraw()

    def _hide_window(self):
        self.root.withdraw()

    def _add_card(self):
        if self._adding:
            return

        front = self.front_text.get("1.0", tk.END).strip()
        back = self.back_text.get("1.0", tk.END).strip()

        if not front or not back:
            self._show_status("問題と解答の両方を入力してください。", "red")
            return

        if len(front) > MAX_INPUT_LENGTH or len(back) > MAX_INPUT_LENGTH:
            self._show_status(f"入力は{MAX_INPUT_LENGTH}文字以内にしてください。", "red")
            return

        deck_name = self.deck_var.get()
        tags = self.config.get("tags", ["anki_quick_add"])
        model_name = self.config.get("model_name", "Basic")

        self._adding = True
        self.add_btn.configure(state="disabled")
        self._show_status("追加中...", "gray")

        def task():
            try:
                self.anki_client.add_note(deck_name, model_name, front, back, tags)
                self.root.after(0, self._on_add_success)
            except AnkiConnectError as e:
                self.root.after(0, lambda: self._on_add_error(str(e)))

        threading.Thread(target=task, daemon=True).start()

    def _on_add_success(self):
        self._adding = False
        self.add_btn.configure(state="normal")
        self._show_status("追加しました!", "green", timeout=3000)
        self._clear_inputs()
        self.front_text.focus_set()

    def _on_add_error(self, message: str):
        self._adding = False
        self.add_btn.configure(state="normal")
        self._show_status(f"エラー: {message}", "red", timeout=5000)

    def _show_status(self, message: str, color: str, timeout: int = 0):
        self.status_var.set(message)
        self.status_label.configure(foreground=color)
        if self._status_clear_id:
            self.root.after_cancel(self._status_clear_id)
            self._status_clear_id = None
        if timeout > 0:
            self._status_clear_id = self.root.after(
                timeout, lambda: self.status_var.set("")
            )

    def _clear_inputs(self):
        self.front_text.delete("1.0", tk.END)
        self.back_text.delete("1.0", tk.END)

    def _check_anki_connection(self):
        def task():
            available = self.anki_client.is_available()
            if available:
                try:
                    decks = self.anki_client.get_deck_names()
                    self.root.after(0, lambda: self._on_connection_success(decks))
                except AnkiConnectError:
                    self.root.after(0, self._on_connection_failed)
            else:
                self.root.after(0, self._on_connection_failed)

        threading.Thread(target=task, daemon=True).start()

    def _on_connection_success(self, decks: list[str]):
        self.deck_combo["values"] = decks
        current = self.deck_var.get()
        if current not in decks and decks:
            self.deck_var.set(decks[0])
        self._show_status("Anki に接続しました。", "green", timeout=3000)

    def _on_connection_failed(self):
        self._show_status(
            "Anki未接続: Ankiを起動しAnkiConnectを有効にしてください。", "red"
        )

    def _save_window_position(self):
        x = self.root.winfo_x()
        y = self.root.winfo_y()
        self.config.set("window_position", [x, y])

    def on_close(self):
        self._save_window_position()
        self.config.set("deck_name", self.deck_var.get())
        self.hotkey_manager.cleanup()
        self.root.destroy()

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.front_text.focus_set()
        self.root.mainloop()
