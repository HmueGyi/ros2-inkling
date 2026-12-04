#!/usr/bin/env python3
"""Calm Tkinter launcher for the Inkling ROS 2 workspaces."""

from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import json
import tkinter as tk
from pathlib import Path
from tkinter import ttk


APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent
API = os.environ.get("ROS2GEN_API", "http://192.168.1.34:8081/v1").rstrip("/")
API_KEY = os.environ.get("ROS2GEN_API_KEY", "")
DEFAULT_DISTRO = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in {"humble", "jazzy"} else "humble"
CUSTOM_WORKSPACE = sys.argv[2] if len(sys.argv) > 2 else ""

COLORS = {
    "background": "#202b33",
    "surface": "#293943",
    "surface_alt": "#314650",
    "foreground": "#e5eeec",
    "muted": "#a7bbb8",
    "teal": "#85c7b8",
    "teal_hover": "#9bd7c8",
    "lavender": "#b9add7",
    "success": "#9bc8a8",
    "error": "#e59b9b",
    "border": "#435a63",
}


class InklingLauncher(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Inkling ROS 2 Launcher")
        self.geometry("760x700")
        self.minsize(640, 600)
        self.configure(bg=COLORS["background"])

        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.busy = False
        self.workspace_path = ""
        self.token_poll_busy = False
        self.context_clear_pending = False
        self.last_token_snapshot: tuple[int, int, int, int, int] | None = None
        self.status_text = tk.StringVar(value="Checking llama-server…")
        self.status_color = COLORS["muted"]
        self.server_detail = tk.StringVar(value=API)
        self.token_used = tk.StringVar(value="—")
        self.token_remaining = tk.StringVar(value="—")
        self.token_detail = tk.StringVar(value="Waiting for llama-server token status…")

        self._style()
        self._build_ui()
        self.after(120, self._drain_events)
        self.check_server()
        self.after(700, self._poll_tokens)

    def _style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background=COLORS["background"])
        style.configure("Card.TFrame", background=COLORS["surface"])
        style.configure("TLabel", background=COLORS["background"], foreground=COLORS["foreground"], font=("Ubuntu", 10))
        style.configure("Title.TLabel", font=("Ubuntu", 20, "bold"), foreground=COLORS["foreground"])
        style.configure("Subtitle.TLabel", foreground=COLORS["muted"], font=("Ubuntu", 10))
        style.configure("CardTitle.TLabel", background=COLORS["surface"], font=("Ubuntu", 11, "bold"))
        style.configure("Status.TLabel", background=COLORS["surface"], font=("Ubuntu", 11, "bold"))
        style.configure("TokenValue.TLabel", background=COLORS["surface"], font=("Ubuntu", 18, "bold"))
        style.configure("TokenBar.Horizontal.TProgressbar", troughcolor=COLORS["surface_alt"], background=COLORS["teal"], bordercolor=COLORS["surface"])
        style.configure("Launch.TButton", font=("Ubuntu", 11, "bold"), padding=(16, 13), background=COLORS["surface_alt"], foreground=COLORS["foreground"], borderwidth=0)
        style.map("Launch.TButton", background=[("active", COLORS["teal"])], foreground=[("active", COLORS["background"])])
        style.configure("Check.TButton", font=("Ubuntu", 9), padding=(11, 7), background=COLORS["surface_alt"], foreground=COLORS["foreground"], borderwidth=0)
        style.map("Check.TButton", background=[("active", COLORS["teal"])], foreground=[("active", COLORS["background"])])

    def _build_ui(self) -> None:
        outer = ttk.Frame(self, padding=26)
        outer.pack(fill="both", expand=True)

        ttk.Label(outer, text="Inkling ROS 2", style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="Prepare a Humble or Jazzy workspace for your existing VS Code Chat.", style="Subtitle.TLabel").pack(anchor="w", pady=(5, 20))

        status = ttk.Frame(outer, style="Card.TFrame", padding=16)
        status.pack(fill="x")
        status_head = ttk.Frame(status, style="Card.TFrame")
        status_head.pack(fill="x")
        ttk.Label(status_head, text="Model server", style="CardTitle.TLabel").pack(side="left")
        self.check_button = ttk.Button(status_head, text="Check connection", style="Check.TButton", command=self.check_server)
        self.check_button.pack(side="right")
        self.status_label = ttk.Label(status, textvariable=self.status_text, style="Status.TLabel", foreground=self.status_color)
        self.status_label.pack(anchor="w", pady=(12, 3))
        ttk.Label(status, textvariable=self.server_detail, style="Subtitle.TLabel").pack(anchor="w")

        token_card = ttk.Frame(outer, style="Card.TFrame", padding=16)
        token_card.pack(fill="x", pady=(12, 0))
        token_head = ttk.Frame(token_card, style="Card.TFrame")
        token_head.pack(fill="x")
        ttk.Label(token_head, text="Context tokens", style="CardTitle.TLabel").pack(side="left")
        self.clear_context_button = ttk.Button(token_head, text="Clear context", style="Check.TButton", command=self.clear_context)
        self.clear_context_button.pack(side="right")
        token_values = ttk.Frame(token_card, style="Card.TFrame")
        token_values.pack(fill="x", pady=(10, 4))
        token_used_box = ttk.Frame(token_values, style="Card.TFrame")
        token_used_box.pack(side="left", fill="x", expand=True)
        ttk.Label(token_used_box, text="Used / context", style="Subtitle.TLabel").pack(anchor="w")
        ttk.Label(token_used_box, textvariable=self.token_used, style="TokenValue.TLabel").pack(anchor="w", pady=(3, 0))
        token_remaining_box = ttk.Frame(token_values, style="Card.TFrame")
        token_remaining_box.pack(side="left", fill="x", expand=True)
        ttk.Label(token_remaining_box, text="Remaining", style="Subtitle.TLabel").pack(anchor="w")
        ttk.Label(token_remaining_box, textvariable=self.token_remaining, style="TokenValue.TLabel", foreground=COLORS["teal"]).pack(anchor="w", pady=(3, 0))
        self.token_progress = ttk.Progressbar(token_card, style="TokenBar.Horizontal.TProgressbar", mode="determinate", maximum=100, value=0)
        self.token_progress.pack(fill="x", pady=(8, 7))
        ttk.Label(token_card, textvariable=self.token_detail, style="Subtitle.TLabel", wraplength=680).pack(anchor="w")

        ttk.Label(outer, text="Choose a ROS 2 workspace", font=("Ubuntu", 13, "bold")).pack(anchor="w", pady=(24, 11))
        button_row = ttk.Frame(outer)
        button_row.pack(fill="x")
        self.humble_button = ttk.Button(button_row, text="Start Humble Workspace", style="Launch.TButton", command=lambda: self.prepare("humble"))
        self.humble_button.pack(side="left", fill="x", expand=True, padx=(0, 7))
        self.jazzy_button = ttk.Button(button_row, text="Start Jazzy Workspace", style="Launch.TButton", command=lambda: self.prepare("jazzy"))
        self.jazzy_button.pack(side="left", fill="x", expand=True, padx=(7, 0))

        output_head = ttk.Frame(outer)
        output_head.pack(fill="x", pady=(23, 8))
        ttk.Label(output_head, text="Status and activity", font=("Ubuntu", 11, "bold")).pack(side="left")
        self.copy_button = ttk.Button(output_head, text="Copy workspace path", style="Check.TButton", command=self.copy_path, state="disabled")
        self.copy_button.pack(side="right")

        self.output = tk.Text(
            outer,
            height=12,
            wrap="word",
            state="disabled",
            bg=COLORS["surface"],
            fg=COLORS["foreground"],
            insertbackground=COLORS["foreground"],
            selectbackground=COLORS["surface_alt"],
            relief="flat",
            padx=12,
            pady=10,
            font=("Ubuntu Mono", 9),
        )
        self.output.pack(fill="both", expand=True)
        self.output.tag_configure("success", foreground=COLORS["success"])
        self.output.tag_configure("error", foreground=COLORS["error"])
        self.output.tag_configure("muted", foreground=COLORS["muted"])

        ttk.Label(
            outer,
            text="This window prepares workspaces only. It does not launch VS Code or start ROS nodes.",
            style="Subtitle.TLabel",
            wraplength=690,
        ).pack(anchor="w", pady=(12, 0))

    def _append(self, text: str, tag: str | None = None) -> None:
        self.output.configure(state="normal")
        self.output.insert("end", text, tag or ())
        self.output.see("end")
        self.output.configure(state="disabled")

    def _set_busy(self, busy: bool) -> None:
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.humble_button.configure(state=state)
        self.jazzy_button.configure(state=state)
        self.check_button.configure(state=state)

    def check_server(self) -> None:
        if self.busy:
            return
        self.status_text.set("Checking llama-server…")
        self._set_status_color(COLORS["muted"])
        threading.Thread(target=self._check_server_worker, daemon=True).start()

    def _check_server_worker(self) -> None:
        headers = {"Accept": "application/json"}
        if API_KEY:
            headers["Authorization"] = f"Bearer {API_KEY}"
        request = urllib.request.Request(f"{API}/models", headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                payload = json.loads(response.read().decode("utf-8"))
            models = payload.get("data", [])
            model = models[0].get("id", "unknown") if models else "no model returned"
            self.events.put(("server", (True, f"Connected · {model}")))
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as error:
            self.events.put(("server", (False, f"Not reachable · {error}")))

    def _poll_tokens(self) -> None:
        if not self.token_poll_busy and not self.context_clear_pending:
            self.token_poll_busy = True
            threading.Thread(target=self._token_worker, daemon=True).start()
        self.after(1200, self._poll_tokens)

    def _token_worker(self) -> None:
        headers = {"Accept": "application/json"}
        if API_KEY:
            headers["Authorization"] = f"Bearer {API_KEY}"
        server_root = API[:-3] if API.endswith("/v1") else API
        request = urllib.request.Request(f"{server_root}/slots", headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=4) as response:
                slots = json.loads(response.read().decode("utf-8"))
            if not isinstance(slots, list):
                raise ValueError("Unexpected /slots response")
            active = [slot for slot in slots if isinstance(slot, dict) and slot.get("is_processing")]
            if not active:
                self.events.put(("tokens", ("idle", None)))
                return

            used = 0
            capacity = 0
            prompt_total = 0
            decoded_total = 0
            for slot in active:
                prompt_tokens = slot.get("n_prompt_tokens")
                next_token = slot.get("next_token") or {}
                if isinstance(next_token, dict):
                    decoded = next_token.get("n_decoded")
                elif isinstance(next_token, list):
                    decoded_values = [item.get("n_decoded") for item in next_token if isinstance(item, dict)]
                    decoded = sum(value for value in decoded_values if isinstance(value, (int, float))) if decoded_values else None
                else:
                    decoded = None
                context = slot.get("n_ctx")
                if not isinstance(prompt_tokens, (int, float)) or not isinstance(decoded, (int, float)):
                    raise ValueError("This llama.cpp build does not expose prompt token counts")
                if not isinstance(context, (int, float)):
                    raise ValueError("llama-server did not report the context limit")
                prompt_total += max(0, int(prompt_tokens))
                decoded_total += max(0, int(decoded))
                capacity += int(context)
            used = prompt_total + decoded_total
            remaining = max(0, capacity - used)
            self.events.put(("tokens", ("active", (used, remaining, capacity, len(active), prompt_total, decoded_total))))
        except (urllib.error.URLError, TimeoutError, ValueError, OSError, TypeError) as error:
            self.events.put(("tokens", ("error", str(error))))
        finally:
            self.token_poll_busy = False

    def clear_context(self) -> None:
        if self.context_clear_pending:
            return
        self.context_clear_pending = True
        self.clear_context_button.configure(state="disabled")
        self.token_detail.set("Checking server slot before clearing context…")
        threading.Thread(target=self._clear_context_worker, daemon=True).start()

    def _clear_context_worker(self) -> None:
        headers = {"Accept": "application/json"}
        if API_KEY:
            headers["Authorization"] = f"Bearer {API_KEY}"
        server_root = API[:-3] if API.endswith("/v1") else API
        try:
            slots_request = urllib.request.Request(f"{server_root}/slots", headers=headers)
            with urllib.request.urlopen(slots_request, timeout=5) as response:
                slots = json.loads(response.read().decode("utf-8"))
            if not isinstance(slots, list) or not slots:
                raise ValueError("llama-server returned no slots")
            if any(isinstance(slot, dict) and slot.get("is_processing") for slot in slots):
                self.events.put(("context_cleared", (False, "Inference is still active on the server. Wait for the slot to become idle after stopping the chat request, then retry.")))
                return

            capacity = 0
            for slot in slots:
                if not isinstance(slot, dict) or not isinstance(slot.get("id"), int):
                    continue
                slot_id = slot["id"]
                request = urllib.request.Request(
                    f"{server_root}/slots/{slot_id}?action=erase",
                    data=b"",
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(request, timeout=10):
                    pass
                context = slot.get("n_ctx")
                if isinstance(context, (int, float)):
                    capacity += int(context)
            if capacity <= 0:
                raise ValueError("Could not read the context limit from llama-server")
            self.events.put(("context_cleared", (True, capacity)))
        except urllib.error.HTTPError as error:
            if error.code in {400, 404, 405, 501}:
                message = "This server cannot erase slot context. Restart llama-server with --slot-save-path, then try again."
            else:
                message = f"llama-server returned HTTP {error.code}: {error.reason}"
            self.events.put(("context_cleared", (False, message)))
        except (urllib.error.URLError, TimeoutError, ValueError, OSError, TypeError) as error:
            self.events.put(("context_cleared", (False, str(error))))

    def prepare(self, distro: str) -> None:
        if self.busy:
            return
        self._set_busy(True)
        self.workspace_path = ""
        self.copy_button.configure(state="disabled")
        self.status_text.set(f"Preparing ROS 2 {distro.title()}…")
        self._set_status_color(COLORS["muted"])
        self._append(f"\nPreparing ROS 2 {distro.title()} workspace…\n", "muted")
        threading.Thread(target=self._prepare_worker, args=(distro,), daemon=True).start()

    def _prepare_worker(self, distro: str) -> None:
        workspace_name = CUSTOM_WORKSPACE if distro == DEFAULT_DISTRO and CUSTOM_WORKSPACE else f"inkling_{distro}"
        command = [str(APP_DIR / "prepare_workspace.sh"), distro, workspace_name]
        environment = os.environ.copy()
        environment.setdefault("ROS2GEN_API", API)
        try:
            process = subprocess.Popen(
                command,
                cwd=REPO_ROOT,
                env=environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            assert process.stdout is not None
            for line in process.stdout:
                self.events.put(("log", line))
            result = process.wait()
            self.events.put(("prepared", (result == 0, workspace_name, distro)))
        except OSError as error:
            self.events.put(("log", f"ERROR: Could not start workspace setup: {error}\n"))
            self.events.put(("prepared", (False, workspace_name, distro)))

    def copy_path(self) -> None:
        if not self.workspace_path:
            return
        self.clipboard_clear()
        self.clipboard_append(self.workspace_path)
        self.status_text.set("Workspace path copied to clipboard")
        self._set_status_color(COLORS["success"])

    def _set_status_color(self, color: str) -> None:
        self.status_color = color
        self.status_label.configure(foreground=color)

    def _drain_events(self) -> None:
        while True:
            try:
                kind, payload = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                line = str(payload)
                tag = "error" if "ERROR:" in line else None
                self._append(line, tag)
            elif kind == "server":
                ok, detail = payload  # type: ignore[misc]
                self.status_text.set("llama-server is reachable" if ok else "llama-server is unavailable")
                self._set_status_color(COLORS["success"] if ok else COLORS["error"])
                self.server_detail.set(f"{API} · {detail}")
            elif kind == "tokens":
                state, data = payload  # type: ignore[misc]
                if state == "active":
                    used, remaining, capacity, active_slots, prompt_tokens, decoded_tokens = data
                    self.last_token_snapshot = (used, remaining, capacity, prompt_tokens, decoded_tokens)
                    self._show_token_counts(used, remaining, capacity)
                    self.token_detail.set(
                        f"Live slot · prompt {prompt_tokens:,} + generated {decoded_tokens:,} = "
                        f"{used:,} / {capacity:,} tokens · {active_slots} active."
                    )
                elif state == "idle":
                    if self.last_token_snapshot:
                        used, remaining, capacity, prompt_tokens, decoded_tokens = self.last_token_snapshot
                        self._show_token_counts(used, remaining, capacity)
                        self.token_detail.set(
                            f"Idle · last sample: prompt {prompt_tokens:,} + generated {decoded_tokens:,} = "
                            f"{used:,} / {capacity:,} tokens"
                        )
                    else:
                        self.token_used.set("—")
                        self.token_remaining.set("—")
                        self.token_progress.configure(value=0)
                        self.token_detail.set("Idle · token counts appear while a request is active")
                else:
                    message = str(data)
                    if self.last_token_snapshot:
                        used, remaining, capacity, _, _ = self.last_token_snapshot
                        self._show_token_counts(used, remaining, capacity)
                    self.token_detail.set(f"Token counts unavailable · {message}")
            elif kind == "context_cleared":
                self.context_clear_pending = False
                ok, detail = payload  # type: ignore[misc]
                self.clear_context_button.configure(state="normal")
                if ok:
                    capacity = int(detail)
                    self.last_token_snapshot = (0, capacity, capacity, 0, 0)
                    self._show_token_counts(0, capacity, capacity)
                    self.token_detail.set(f"Context cleared · 0 / {capacity:,} tokens · limit unchanged")
                else:
                    self.token_detail.set(f"Context not cleared · {detail}")
            elif kind == "prepared":
                ok, workspace_name, distro = payload  # type: ignore[misc]
                self._set_busy(False)
                if ok:
                    root = Path(os.environ.get("ROS2_AGENT_ROOT", Path.home() / "ros2_agent_ws"))
                    self.workspace_path = str(root / workspace_name)
                    self.copy_button.configure(state="normal")
                    self.status_text.set(f"ROS 2 {distro.title()} workspace is ready")
                    self._set_status_color(COLORS["success"])
                    self._append("\nReady. Open the copied folder in your existing VS Code window.\n", "success")
                else:
                    self.status_text.set("Workspace setup failed")
                    self._set_status_color(COLORS["error"])
        self.after(120, self._drain_events)

    def _show_token_counts(self, used: int, remaining: int, capacity: int) -> None:
        self.token_used.set(f"{self._compact_tokens(used)} / {self._compact_tokens(capacity)}")
        self.token_remaining.set(self._compact_tokens(remaining))
        percent = (used / capacity * 100) if capacity > 0 else 0
        self.token_progress.configure(value=min(100, percent))

    @staticmethod
    def _compact_tokens(count: int) -> str:
        if count >= 1_000_000:
            return f"{count / 1_000_000:.1f}M".replace(".0M", "M")
        if count >= 1_000:
            return f"{count / 1_000:.0f}K"
        return f"{count:,}"


if __name__ == "__main__":
    InklingLauncher().mainloop()
