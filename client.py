import argparse
import queue
import socket
import threading

from protocol import clean_text, clean_username, recv_line, send


class ChatClient:
    def __init__(self, host, port, username):
        self.username = clean_username(username)
        self.events = queue.Queue()
        self.sock = socket.create_connection((host, port), timeout=5)
        self.sock.settimeout(None)
        self.lock = threading.Lock()
        self.closed = threading.Event()
        send(self.sock, {"type": "join", "username": self.username})
        threading.Thread(target=self._receive_loop, daemon=True).start()

    def _send(self, payload):
        with self.lock:
            if self.closed.is_set():
                raise ConnectionError("Connection is closed.")
            send(self.sock, payload)

    def send_chat(self, text):
        self._send({"type": "chat", "text": clean_text(text)})

    def request_users(self):
        self._send({"type": "users"})

    def _receive_loop(self):
        try:
            with self.sock.makefile("r", encoding="utf-8", newline="\n") as reader:
                for line in reader:
                    if self.closed.is_set():
                        break
                    try:
                        self.events.put(recv_line(line))
                    except Exception:
                        self.events.put({"type": "error", "text": "Invalid message from server."})
        except Exception as e:
            if not self.closed.is_set():
                self.events.put({"type": "error", "text": f"Connection error: {e}"})
        finally:
            self.closed.set()
            self.events.put({"type": "disconnected", "text": "Disconnected from server."})

    def close(self):
        if self.closed.is_set():
            return
        try:
            self._send({"type": "leave"})
        except Exception:
            pass
        self.closed.set()
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


def run_terminal_client(host, port, username):
    try:
        client = ChatClient(host, port, username)
    except Exception as e:
        print(f"Could not connect: {e}")
        return

    def show_events():
        while True:
            event = client.events.get()
            kind = event.get("type")
            if kind == "welcome":
                print(f"Connected as {event['username']}. Commands: /users, /quit")
            elif kind == "chat":
                print(f"[{event.get('time', '--:--:--')}] {event.get('username')}: {event.get('text')}")
            elif kind == "system":
                print(f"* {event.get('text')}")
            elif kind == "users":
                print("Online:", ", ".join(event.get("users", [])))
            elif kind == "error":
                print(f"Error: {event.get('text')}")
            elif kind == "disconnected":
                print(event.get("text"))
                break

    threading.Thread(target=show_events, daemon=True).start()
    try:
        while not client.closed.is_set():
            text = input("> ").strip()
            if text.lower() == "/quit":
                break
            if text.lower() == "/users":
                client.request_users()
            elif text:
                client.send_chat(text)
    except (EOFError, KeyboardInterrupt):
        pass
    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser(description="Terminal client for the multi-client chat")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--username", required=True)
    args = parser.parse_args()
    run_terminal_client(args.host, args.port, args.username)


if __name__ == "__main__":
    main()
