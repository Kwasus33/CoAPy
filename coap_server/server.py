import socket

class Server:
    def __init__(self) -> None:
        self.sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM,
        )

        self.sock.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1,
        )