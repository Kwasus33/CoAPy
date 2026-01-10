from types import FrameType, TracebackType
import socket
import signal

from .router import Router
from .resources.resource import Resource

from src.utils.constant import LOCALHOST, COAP_PORT, BUFFER_SIZE, SOCKET_TIMEOUT
from src.utils.exceptions import CoAPBaseException
from src.utils.logger import logger

from src.datagram.codec import (
    CoAPCodec,
    CoAPMessage,
    CoAPMethod,
    CoAPHeaderInfo,
    CoAPType,
)
from src.datagram.decorators import trap_socket_errors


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
        self._sock: socket.socket | None = None
        self._running: bool = False

        self._codec = CoAPCodec()
        self._router = Router()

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

    def __enter__(self) -> "CoAPServer":
        """
        Helper for 'with' usage.
        """
        return self

    def __exit__(
        self,
        _exec_type: type[BaseException] | None,
        _exec_val: BaseException | None,
        _exec_tb: TracebackType | None,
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

                    msg = self._prep_response(msg)
                    response: bytes = self._codec.encode(msg)

                    self._sock.sendto(response, addr)
                    logger.info(f"Encoded server response: {msg} sent to {addr}")
                    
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

    def _prep_response(self, msg: CoAPMessage) -> CoAPMessage:
        """
        Docstring for _prep_response
        """
        path = self._extract_path(msg)

        resource: Resource = self._router.resolve(path)
        if not resource:
            return self._handle_invalid_request(msg, 132, "Not Found")

        method = CoAPMethod(msg.code)

        if method is CoAPMethod.GET:
            return resource.handle_get(msg)
        if method is CoAPMethod.POST:
            return resource.handle_post(msg)
        if method is CoAPMethod.PUT:
            return resource.handle_put(msg)
        if method is CoAPMethod.DELETE:
            return resource.handle_delete(msg)

        return self._handle_invalid_request(msg, 133, "Method Not Allowed")

    def _extract_path(self, msg: CoAPMessage) -> str:
        """
        Docstring for _extract_path
        """
        parts = msg.options.get(11, [])
        return "/" + "/".join(p.decode("utf-8") for p in parts)

    def _register_signals(self) -> None:
        """
        Registers common shutdown signals.
        """
        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

    def _handle_signal(self, signum: int, _frame: FrameType | None) -> None:
        """
        Logs the signal then shuts down the server.
        """
        logger.info(f"Got signal {signum}. Stopping the server...")
        self.stop()

    def _handle_invalid_request(self, msg: CoAPMessage, code: int, payload: str):
        header_info = CoAPHeaderInfo(
            version=msg.header_info.version,
            message_type=CoAPType.ACK,
            token_length=msg.header_info.token_length,
        )
        return CoAPMessage(
            header_info=header_info,
            code=code,
            message_id=msg.message_id,
            token=msg.token,
            payload=payload.encode("utf-8"),
        )
