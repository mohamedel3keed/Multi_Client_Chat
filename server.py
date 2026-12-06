import argparse
import socket
import threading
from datetime import datetime

from protocol import clean_text, clean_username, recv_line, send


class ChatServer:
    def __init__(self, host="0.0.0.0", port=5000):
        self.host = host
        self.port = port
        self.clients = {}  # conn -> {"username": str, "addr": tuple, "lock": Lock}
        self.lock = threading.RLock()
        self.stop_event = threading.Event()
        self.server_socket = None

    def now(self):
        return datetime.now().strftime("%H:%M:%S")

    def usernames(self):
        with self.lock:
            return sorted((c["username"] for c in self.clients.values()), key=str.casefold)

    def send_to(self, conn, payload):
        with self.lock:
            info = self.clients.get(conn)
        if not info:
            raise ConnectionError("Client not connected.")
        with info["lock"]:
            send(conn, payload)

    def broadcast(self, payload, exclude=None):
        with self.lock:
            targets = [c for c in self.clients if c is not exclude]
        for conn in targets:
            try:
                self.send_to(conn, payload)
            except Exception:
                try:
                    conn.close()
                except OSError:
                    pass

    def send_users(self):
        self.broadcast({"type": "users", "users": self.usernames()})

    def remove(self, conn, announce=False):
        with self.lock:
            info = self.clients.pop(conn, None)
        try:
            conn.close()
        except OSError:
            pass
        if info and announce and not self.stop_event.is_set():
            self.broadcast({"type": "system", "text": f'{info["username"]} left the chat.', "time": self.now()})
            self.send_users()
            print(f'[-] {info["username"]} disconnected')

    def handle_client(self, conn, addr):
        username = None
        joined = False
        reader = None
        try:
            reader = conn.makefile("r", encoding="utf-8", newline="\n")
            first = reader.readline()
            if not first:
                return
            try:
                msg = recv_line(first)
                if msg.get("type") != "join":
                    raise ValueError("First message must be a join request.")
                username = clean_username(msg.get("username", ""))
            except Exception as e:
                send(conn, {"type": "error", "text": str(e)})
                return

            with self.lock:
                if any(c["username"].casefold() == username.casefold() for c in self.clients.values()):
                    send(conn, {"type": "error", "text": "Username is already in use."})
                    return
                self.clients[conn] = {"username": username, "addr": addr, "lock": threading.Lock()}
            joined = True

            self.send_to(conn, {"type": "welcome", "username": username, "users": self.usernames(), "time": self.now()})
            self.broadcast({"type": "system", "text": f"{username} joined the chat.", "time": self.now()}, exclude=conn)
            self.send_users()
            print(f"[+] {username} connected from {addr}")

            for line in reader:
                if self.stop_event.is_set():
                    break
                try:
                    msg = recv_line(line)
                except Exception:
                    self.send_to(conn, {"type": "error", "text": "Invalid message format."})
                    continue

                kind = msg.get("type")
                if kind == "chat":
                    try:
                        text = clean_text(msg.get("text", ""))
                    except ValueError as e:
                        self.send_to(conn, {"type": "error", "text": str(e)})
                        continue
                    self.broadcast({"type": "chat", "username": username, "text": text, "time": self.now()})
                elif kind == "users":
                    self.send_to(conn, {"type": "users", "users": self.usernames()})
                elif kind == "leave":
                    break
                else:
                    self.send_to(conn, {"type": "error", "text": "Unknown request type."})
        except Exception as e:
            if not self.stop_event.is_set():
                print(f"[!] {addr}: {e}")
        finally:
            try:
                if reader:
                    reader.close()
            except Exception:
                pass
            self.remove(conn, announce=joined)

    def serve_forever(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen()
        self.server_socket.settimeout(1.0)
        print(f"Chat server listening on {self.host}:{self.port}")
        try:
            while not self.stop_event.is_set():
                try:
                    conn, addr = self.server_socket.accept()
                except socket.timeout:
                    continue
                except OSError:
                    break
                threading.Thread(target=self.handle_client, args=(conn, addr), daemon=True).start()
        finally:
            self.stop()

    def stop(self):
        if self.stop_event.is_set():
            return
        self.stop_event.set()
        if self.server_socket:
            try:
                self.server_socket.close()
            except OSError:
                pass
        with self.lock:
            conns = list(self.clients.keys())
            self.clients.clear()
        for conn in conns:
            try:
                conn.close()
            except OSError:
                pass
        print("Server stopped.")


def main():
    parser = argparse.ArgumentParser(description="Multi-client TCP chat server")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5000)
    args = parser.parse_args()
    server = ChatServer(args.host, args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.stop()


if __name__ == "__main__":
    main()
