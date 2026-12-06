# Multi-Client Chat Application

A small multi-user chat application built with **Python TCP Sockets** and **Threading**. It includes a server, a reusable client, a terminal client, and a Tkinter graphical interface.

## 1. Requirements

- Python 3.10 or newer is recommended.
- No third-party Python packages are required.
- `tkinter` is included with many Python installations. On some Linux distributions it must be installed separately (for example, the `python3-tk` package).

## 2. Project files

```text
Multi_Client_Chat/
├── server.py       # TCP server; accepts many clients and broadcasts messages
├── client.py       # Reusable client class and terminal client
├── gui.py          # Graphical client interface (Tkinter)
├── protocol.py     # Shared JSON message format and validation
└── README.md       # Setup and usage instructions
```

## 3. Run on one computer

Open a terminal in this folder and start the server:

```bash
python server.py
```

Keep this terminal open. Open another terminal and start the first GUI client:

```bash
python gui.py
```

Open `gui.py` again in another terminal/window to start a second or third client. Enter a different username for each window. Keep the server IP as `127.0.0.1` and the port as `5000`.

You can also use the terminal client:

```bash
python client.py --host 127.0.0.1 --port 5000 --username Alice
```

Terminal commands: `/users` displays the online users and `/quit` leaves the chat.

## 4. Run across computers on the same Wi-Fi/LAN

1. Connect the server computer and client computers to the same network.
2. On the server computer, find its local IPv4 address (for example `192.168.1.10`).
3. Run `python server.py --host 0.0.0.0 --port 5000` on the server computer.
4. Allow inbound TCP traffic on port `5000` in the server computer's firewall, if prompted/required.
5. On each client computer, run `python gui.py` and enter the server computer's local IP address, port `5000`, and a unique username.

Do not use `127.0.0.1` on a different computer: that address always refers to the computer running the client itself.

## 5. How it works

- **TCP Socket:** each client establishes a reliable TCP connection to the server.
- **Client-Server Architecture:** clients send requests to one central server.
- **Threading:** the server creates a separate thread to handle each connected client, so one client waiting for input does not block the others.
- **Broadcasting:** when the server receives a chat message, it sends that message to all connected clients.
- **Disconnect handling:** when a client leaves or its connection breaks, the server removes it and updates the online-user list.
- **Message framing:** messages are UTF-8 JSON objects separated by newline characters (newline-delimited JSON).

## 6. Message types

| Direction | Type | Purpose |
|---|---|---|
| Client → Server | `join` | Join using a username |
| Client → Server | `chat` | Send a chat message |
| Client → Server | `users` | Request the online-user list |
| Client → Server | `leave` | Leave the chat |
| Server → Client | `welcome` | Confirm joining and provide the current users |
| Server → Client | `chat` | Deliver a chat message |
| Server → Client | `system` | Announce joins, leaves, or shutdown |
| Server → Client | `users` | Update the online-user list |
| Server → Client | `error` | Report an invalid request or username |

## 7. Test checklist for the practical demonstration

- [ ] Start the server before starting clients.
- [ ] Connect at least three clients using different usernames.
- [ ] Send a message from Client 1 and verify that all connected clients receive it.
- [ ] Send a message from Client 2 and verify that Client 1 and Client 3 receive it.
- [ ] Verify that the online-user list changes when a client joins or leaves.
- [ ] Try to connect a second client with a username already in use; the server should reject it.
- [ ] Close one client unexpectedly and verify that the remaining clients can continue chatting.
- [ ] Stop the server with `Ctrl+C` and verify that clients are informed/disconnected.

## 8. Limitations / possible future improvements

This is an educational LAN chat application. It does not currently provide user accounts, message encryption, private messaging, persistent chat history, or internet-scale deployment. For a classroom demonstration, run it on localhost or a trusted local network.
