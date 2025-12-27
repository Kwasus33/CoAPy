from .logger import logger
from .constant import LOCALHOST, COAP_PORT, BUFFER_SIZE
from typing import Optional
import socket
import signal
import sys

class CoAPServer:
    def __init__(
            self,
            host: str = LOCALHOST,
            port: int = COAP_PORT,
        ) -> None:

        self._host: str = host
        self._port: int = port
        self._sock: Optional[socket.socket] = None
        self._running: bool = False
    
    def start(self) -> None:
        self._sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM,
        )

        self._sock.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_REUSEADDR,
            1,
        )

        self._sock.bind((
            self._host,
            self._port,
        ))

        self._running = True
        logger.info(f"CoAP Server listening on {self._host}:{self._port}")

        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

        self._loop()
    
    def _loop(self) -> None:
        while self._running:
            data: bytes
            addr: tuple[str, int]
            data, addr = self._sock.recvfrom(BUFFER_SIZE)
            logger.debug(f"Received {len(data)} bytes from {addr}")
    
    def _handle_signal(self, signum: int, _frame: Optional[signal.FrameType]) -> None:
        logger.info(f"Got signal {signum}. Stopping the server...")
        self.stop()
        sys.exit(0)
    
    def stop(self) -> None:
        if self._sock:
            self._running = False
            self._sock.close()
            logger.info("Socket closed.")
