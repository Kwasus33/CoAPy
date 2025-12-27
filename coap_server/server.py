import socket

class Server:
    def __init__(
            self,
            host: str,
            port: int,
            backlog: int = 5,
            verbose: bool = False,
        ) -> None:
        self.verbose = verbose

        self._initialize_socket()

        self.sock.bind((host, port))
        self.sock.listen(backlog)
        self._debug_print(
            f"Listening on port {port} ..."
        )

        client_sock, (client_host, client_port) = self.sock.accept()
        print(client_sock)
        print(f"Accepted on {client_host}:{client_port}")
    
    def _initialize_socket(self) -> None:
        self.sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM,
        )

        self.sock.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1,
        )
    
    def _debug_print(self, message: str) -> None:
        if self.verbose: print(message)
