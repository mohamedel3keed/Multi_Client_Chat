import json

MAX_MESSAGE_LENGTH = 2000
MAX_USERNAME_LENGTH = 20


def send(sock, message):
    sock.sendall((json.dumps(message, ensure_ascii=False) + "\n").encode("utf-8"))


def recv_line(line):
    msg = json.loads(line)
    if not isinstance(msg, dict):
        raise ValueError("Invalid message format.")
    return msg


def clean_username(name):
    name = str(name).strip()
    if not name:
        raise ValueError("Username cannot be empty.")
    if len(name) > MAX_USERNAME_LENGTH:
        raise ValueError(f"Username must be {MAX_USERNAME_LENGTH} characters or fewer.")
    if any(ord(ch) < 32 for ch in name):
        raise ValueError("Username contains invalid characters.")
    return name


def clean_text(text):
    text = str(text).strip()
    if not text:
        raise ValueError("Message cannot be empty.")
    if len(text) > MAX_MESSAGE_LENGTH:
        raise ValueError(f"Message must be {MAX_MESSAGE_LENGTH} characters or fewer.")
    return text
