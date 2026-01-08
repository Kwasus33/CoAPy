from types import FrameType, TracebackType
from typing import Optional
import socket
import signal


from .constant import LOCALHOST, COAP_PORT, BUFFER_SIZE, SOCKET_TIMEOUT
from .exceptions import CoAPBaseException
from .codec import CoAPCodec, CoAPMessage
from .decorators import trap_socket_errors
from .logger import logger

class CoAPServer:
    """
    Main CoAP server class. Handles server lifecycle,
    socket management, and main loop for processing packets.
    """
    def __init__(
            self,
            host: str = LOCALHOST,
            port: int = COAP_PORT,
        ) -> None:
        self._host: str = host
        self._port: int = port
        self._sock: Optional[socket.socket] = None
        self._running: bool = False

        self._codec = CoAPCodec()

    @trap_socket_errors
    def start(self) -> None:
        """
        Binds socket, starts main loop.
        """
        self._sock = self._create_socket()
        self._sock.bind((self._host, self._port))

        self._running = True
        logger.info(f"CoAP Server listening on {self._host}:{self._port}")

        self._register_signals()
        self._loop()
    
    def __enter__(self) -> 'CoAPServer':
        """
        Helper for 'with' usage.
        """
        return self
    
    def __exit__(
            self,
            _exec_type: Optional[type[BaseException]],
            _exec_val: Optional[BaseException],
            _exec_tb: Optional[TracebackType]
        ) -> None:
        self.stop()

    def stop(self) -> None:
        """
        Stops the server, closes socket.
        """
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

    def _create_socket(self) -> socket.socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.settimeout(SOCKET_TIMEOUT)
        return sock

    def _loop(self) -> None:
        """
        Main event loop for receiving and processing packets.
        Receives raw data, sends it to codec for parsing.
        """
        while self._running:
            try:
                if self._sock is None:
                    break

                data: bytes
                addr: tuple[str, int]
                data, addr = self._sock.recvfrom(BUFFER_SIZE)

                logger.debug(f"Received {len(data)} bytes from {addr}")

                try:
                    msg: CoAPMessage = self._codec.decode(data)
                    logger.info(f"Parsed: {msg} from {addr}")

                    # TODO: handle request by router
    
                except CoAPBaseException as e:
                    logger.error(f"Malformed packet from {addr}: {e}")
                except Exception as e:
                    logger.error(f"Codec critical error: {e}")
            
            except socket.timeout:
                continue

            except OSError as e:
                if not self._running:
                    break

                logger.error(f"Socket error occurred: {e}")

            except Exception as e:
                logger.exception(f"Unexpected error processing packet: {e}")

    def _register_signals(self) -> None:
        """
        Registers common shutdown signals.
        """
        signal.signal(signal.SIGINT, self._handle_signal) 
        signal.signal(signal.SIGTERM, self._handle_signal)

    def _handle_signal(self, signum: int, _frame: Optional[FrameType]) -> None:
        """
        Logs the signal then shuts down the server.
        """
        logger.info(f"Got signal {signum}. Stopping the server...")
        self.stop()
