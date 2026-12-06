import queue
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

from client import ChatClient


class ChatGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Multi-Client Chat")
        self.root.geometry("850x560")
        self.client = None
        self.ui_events = queue.Queue()

        self.host = tk.StringVar(value="127.0.0.1")
        self.port = tk.StringVar(value="5000")
        self.username = tk.StringVar()
        self.status = tk.StringVar(value="Not connected")
        self.message = tk.StringVar()

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(100, self.process_events)

    def _build_ui(self):
        top = ttk.LabelFrame(self.root, text="Connection", padding=8)
        top.pack(fill="x", padx=10, pady=8)
        ttk.Label(top, text="Host:").grid(row=0, column=0)
        ttk.Entry(top, textvariable=self.host, width=16).grid(row=0, column=1, padx=5)
        ttk.Label(top, text="Port:").grid(row=0, column=2)
        ttk.Entry(top, textvariable=self.port, width=8).grid(row=0, column=3, padx=5)
        ttk.Label(top, text="Username:").grid(row=0, column=4)
        ttk.Entry(top, textvariable=self.username, width=16).grid(row=0, column=5, padx=5)
        self.connect_btn = ttk.Button(top, text="Connect", command=self.connect_or_disconnect)
        self.connect_btn.grid(row=0, column=6, padx=5)

        mid = ttk.Frame(self.root, padding=(10, 0))
        mid.pack(fill="both", expand=True)
        chat_box = ttk.LabelFrame(mid, text="Chat", padding=6)
        chat_box.pack(side="left", fill="both", expand=True)
        self.chat = scrolledtext.ScrolledText(chat_box, wrap="word", state="disabled", height=20)
        self.chat.pack(fill="both", expand=True)
        self.chat.tag_config("system", foreground="#555555")
        self.chat.tag_config("own", foreground="#0a7a33")
        self.chat.tag_config("error", foreground="#cc0000")

        users_box = ttk.LabelFrame(mid, text="Online Users", padding=6)
        users_box.pack(side="right", fill="y", padx=(8, 0))
        self.users = tk.Listbox(users_box, width=18, height=20)
        self.users.pack(fill="both", expand=True)
        ttk.Button(users_box, text="Refresh", command=self.refresh_users).pack(fill="x", pady=(6, 0))

        bottom = ttk.Frame(self.root, padding=10)
        bottom.pack(fill="x")
        self.entry = ttk.Entry(bottom, textvariable=self.message, state="disabled")
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry.bind("<Return>", self.send_message)
        self.send_btn = ttk.Button(bottom, text="Send", command=self.send_message, state="disabled")
        self.send_btn.pack(side="right")

        ttk.Label(self.root, textvariable=self.status, relief="sunken", anchor="w", padding=4).pack(
            fill="x", side="bottom"
        )

    def log(self, text, tag=""):
        self.chat.configure(state="normal")
        self.chat.insert("end", text + "\n", tag)
        self.chat.see("end")
        self.chat.configure(state="disabled")

    def connect_or_disconnect(self):
        if self.client:
            self.disconnect()
            return
        host = self.host.get().strip()
        name = self.username.get().strip()
        try:
            port = int(self.port.get())
            if not 1 <= port <= 65535:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Port must be a number between 1 and 65535.")
            return
        if not host or not name:
            messagebox.showerror("Error", "Enter host and username.")
            return
        self.status.set("Connecting...")
        self.connect_btn.configure(state="disabled")
        threading.Thread(target=self._connect_worker, args=(host, port, name), daemon=True).start()

    def _connect_worker(self, host, port, name):
        try:
            self.ui_events.put(("ready", ChatClient(host, port, name)))
        except Exception as e:
            self.ui_events.put(("error", str(e)))

    def disconnect(self):
        if self.client:
            self.client.close()
            self.client = None
        self.set_connected(False)
        self.status.set("Not connected")
        self.log("Disconnected.", "system")

    def set_connected(self, connected):
        self.connect_btn.configure(text="Disconnect" if connected else "Connect", state="normal")
        self.entry.configure(state="normal" if connected else "disabled")
        self.send_btn.configure(state="normal" if connected else "disabled")
        if not connected:
            self.users.delete(0, "end")

    def send_message(self, _event=None):
        if not self.client:
            return "break"
        text = self.message.get().strip()
        if not text:
            return "break"
        try:
            self.client.send_chat(text)
            self.message.set("")
        except Exception as e:
            messagebox.showerror("Error", str(e))
        return "break"

    def refresh_users(self):
        if self.client:
            try:
                self.client.request_users()
            except Exception as e:
                self.log(f"Could not refresh users: {e}", "error")

    def process_events(self):
        try:
            while True:
                kind, value = self.ui_events.get_nowait()
                if kind == "ready":
                    self.client = value
                    self.set_connected(True)
                    self.status.set(f"Connected to {self.host.get()}:{self.port.get()}")
                    self.log("Connected. Joining chat...", "system")
                else:
                    self.set_connected(False)
                    self.status.set("Connection failed")
                    self.log(f"Connection failed: {value}", "error")
                    messagebox.showerror("Connection Failed", value)
        except queue.Empty:
            pass

        if self.client:
            try:
                while True:
                    self.handle_server_event(self.client.events.get_nowait())
            except queue.Empty:
                pass
        self.root.after(100, self.process_events)

    def handle_server_event(self, event):
        kind = event.get("type")
        if kind == "welcome":
            self.status.set(f"Connected as {event.get('username')}")
            self.log(f"Welcome, {event.get('username')}!", "system")
            self.update_users(event.get("users", []))
        elif kind == "chat":
            name = event.get("username", "Unknown")
            tag = "own" if name == self.username.get().strip() else ""
            self.log(f"[{event.get('time', '--:--:--')}] {name}: {event.get('text', '')}", tag)
        elif kind == "system":
            self.log(f"* {event.get('text', '')}", "system")
        elif kind == "users":
            self.update_users(event.get("users", []))
        elif kind == "error":
            self.log(f"Error: {event.get('text', '')}", "error")
        elif kind == "disconnected":
            self.log(event.get("text", "Disconnected."), "system")
            self.client = None
            self.set_connected(False)
            self.status.set("Not connected")

    def update_users(self, names):
        self.users.delete(0, "end")
        for name in names:
            self.users.insert("end", name)

    def on_close(self):
        if self.client:
            self.client.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    ChatGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
