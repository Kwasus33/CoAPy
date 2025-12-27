from .logger import logger
from .constant import LOCALHOST, COAP_PORT, BUFFER_SIZE
from typing import Optional
from types import FrameType
import socket
import signal
import sys
import errno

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
        try:
            self._sock = self._create_socket()
            self._sock.bind((self._host, self._port))
        except PermissionError:
            self._handle_permission_error()
        except OSError as e:
            self._handle_os_error(e)

        self._running = True
        logger.info(f"CoAP Server listening on {self._host}:{self._port}")

        self._register_signals()
        self._loop()

    def _create_socket(self) -> socket.socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        return sock

    def _handle_permission_error(self) -> None:
        logger.error(f"Permission denied: Cannot bind to port {self._port}. Try using sudo or a port > 1024.")
        sys.exit(1)

    def _handle_os_error(self, e: OSError) -> None:
        if e.errno == errno.EADDRINUSE:
            logger.error(f"Port {self._port} is already in use by another process.")
        else:
            logger.error(f"Failed to start server: {e}")
        sys.exit(1)

    def _loop(self) -> None:
        while self._running:
            try:
                if self._sock is None:
                    break

                data: bytes
                addr: tuple[str, int]
                data, addr = self._sock.recvfrom(BUFFER_SIZE)

                logger.debug(f"Received {len(data)} bytes from {addr}")

            except OSError as e:
                if not self._running:
                    break

                logger.error(f"Socket error occurred: {e}")

            except Exception as e:
                logger.exception(f"Unexpected error processing packet: {e}")

    def _register_signals(self) -> None:
        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

    def _handle_signal(self, signum: int, _frame: Optional[FrameType]) -> None:
        logger.info(f"Got signal {signum}. Stopping the server...")
        self._stop()

    def _stop(self) -> None:
        if self._running:
            self._running = False
            if self._sock:
                try:
                    self._sock.close()
                except OSError as e:
                    logger.warning(f"Error while closing socket: {e}")
                finally:
                    self._sock = None
                logger.info("Socket closed.")