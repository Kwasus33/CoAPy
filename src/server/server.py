from .logger import logger
from .constant import LOCALHOST, COAP_PORT, BUFFER_SIZE
from typing import Optional
import socket

class CoAPServer:
    def __init__(
            self,
            host: str = LOCALHOST,
            port: int = COAP_PORT,
        ) -> None:

        self.host: str = host
        self.port: str = port
        self.sock: Optional[socket.socket] = None
        self._running: bool = False
    
    def start(self) -> None:
        self.sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM,
        )

        self.sock.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1,
        )

        self.sock.bind((
            self.host,
            self.port,
        ))

        self._running = True
        logger.info(f"CoAP Server listening on {self.host}:{self.port}")

        self._loop()
    
    def _loop(self) -> None:
        while self._running:
            data, addr = self.sock.recvfrom(BUFFER_SIZE)
            logger.debug(f"Received {len(data)} bytes from {addr}")
    
    def stop(self) -> None:
        if self.sock:
            self.sock.close()
            logger.info("Socket closed.")
