import signal
import socket
import select
from concurrent.futures import ThreadPoolExecutor
from types import FrameType, TracebackType
from typing import Tuple

from src.datagram.codec import (
    CoAPCodec,
    CoAPHeaderInfo,
    CoAPMessage,
    CoAPMethod,
    CoAPType,
)
from src.datagram.decorators import trap_socket_errors
from src.utils.constant import (
    BUFFER_SIZE,
    COAP_PORT,
    LOCALHOST,
    SOCKET_TIMEOUT
)
from src.utils.exceptions import CoAPBaseException
from src.utils.logger import logger

from .reliability import ReliabilityLayer
from .resources.resource import Resource
from .router import Router


class CoAPServer:
    """
    Main CoAP server class. Handles server lifecycle,
    socket management, and main loop for processing packets.
    """

    def __init__(
        self,
        host: str = LOCALHOST,
        port: int = COAP_PORT,
        max_workers: int = 5,
    ) -> None:
        """
        Initializes CoAP server instance on the specified host and port with a thread pool.
        """
        self._host: str = host
        self._port: int = port
        self._sock: socket.socket | None = None
        self._running: bool = False
        self._max_workers: int = max_workers

        self._codec = CoAPCodec()
        self._router = Router()
        self._reliability = ReliabilityLayer()

        self._executor: ThreadPoolExecutor | None = None

    @trap_socket_errors
    def start(self) -> None:
        """
        Starts CoAP server's main loop.

        Initializes the UDP socket and binds it to the specified host and port.

        Creates a thread pool for handling requests concurrently.
        """
        self._sock = self._create_socket()
        self._sock.bind((self._host, self._port))
        self._executor = ThreadPoolExecutor(max_workers=self._max_workers)

        self._running = True
        logger.info(
            f"CoAP Server listening on {self._host}:{self._port} with {self._max_workers} workers"
        )

        self._register_signals()
        self._loop()

    def __enter__(self) -> "CoAPServer":
        """
        Enables use of the server as a context manager (support for 'with' statement).
        """
        return self

    def __exit__(
        self,
        _exec_type: type[BaseException] | None,
        _exec_val: BaseException | None,
        _exec_tb: TracebackType | None,
    ) -> None:
        """
        Handles exiting from the context manager.

        Makes sure to stop the server and clean up resources.
        """
        self.stop()

    def stop(self) -> None:
        """
        Stops the server, closes the socket and shuts down the thread pool.
        """
        if self._running:
            self._running = False

            if self._executor:
                logger.info("Shutting down thread pool...")
                self._executor.shutdown(wait=True, cancel_futures=False)
                self._executor = None

            if self._sock:
                try:
                    self._sock.close()
                except OSError as e:
                    logger.warning(f"Error while closing socket: {e}")
                finally:
                    self._sock = None
                logger.info("Socket closed.")

    def _create_socket(self) -> socket.socket:
        """
        Creates and returns a UDP socket configured for the server.
        """
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.settimeout(SOCKET_TIMEOUT)
        return sock

    def _loop(self) -> None:
        """
        Main event loop for receiving and processing packets using select.
        Receives raw data, sends it to codec for parsing.
        """
        logger.info("Entering main loop...")

        while self._running:
            try:
                if self._sock is None or self._executor is None:
                    break

                ready_to_read, _, _ = select.select([self._sock], [], [], 1.0)

                if self._sock:
                    self._reliability.process_retransmissions(self._sock)

                if self._sock in ready_to_read:
                    try:
                        data: bytes
                        addr: tuple[str, int]
                        data, addr = self._sock.recvfrom(BUFFER_SIZE)

                        logger.debug(f"Received {len(data)} bytes from {addr}")

                        self._executor.submit(self._process_request, data, addr)

                    except OSError as e:
                        logger.error(f"Error reading from socket: {e}")

            except OSError as e:
                if not self._running:
                    break
                logger.error(f"Select loop error: {e}")
            except Exception as e:
                logger.exception(f"Unexpected error in loop: {e}")

    def _process_request(self, data: bytes, addr: Tuple[int, str]) -> None:
        """
        Processes the request and sends the response inside the worker thread.
        """
        try:
            try:
                msg = self._codec.decode(data)
            except CoAPBaseException:
                msg = None

            if msg and msg.header_info.message_type in (CoAPType.ACK, CoAPType.RST):
                self._reliability.handle_ack(addr, msg)
                return

            if msg:
                cached_response = self._reliability.is_duplicate(addr, msg)
                if cached_response:
                    if self._sock:
                        logger.info(f"Resending cached response to {addr}")
                        self._sock.sendto(cached_response, addr)
                    return

            response_bytes, response_msg, request_msg = self._handle_request(data, addr)

            if self._sock:
                self._reliability.send_message(self._sock, response_bytes, response_msg, addr)

                self._reliability.cache_response(addr, request_msg, response_bytes)

                if response_msg.header_info.message_type is CoAPType.NON:
                    logger.info(f"Encoded server response: {response_msg}")

        except Exception as e:
            logger.exception(f"Error handling request from {addr}: {e}")

    def _handle_request(
        self, data: bytes, addr: tuple[str, int]
    ) -> tuple[bytes, CoAPMessage, CoAPMessage]:
        """
        Processes incoming data, decodes it and prepares response bytes.
        """
        msg: CoAPMessage | None = None
        try:
            msg = self._codec.decode(data)
            logger.info(f"Parsed: {msg} from {addr}")
            response: CoAPMessage = self._prep_response(msg)

        # RST (reset) code sent if received data packet is malformed
        except CoAPBaseException as e:
            logger.warning(f"Malformed packet from {addr}: {e}")
            response: CoAPMessage = self._handle_invalid_request(
                msg=msg, code=0, payload="Malformed datagram", type=CoAPType.RST
            )

        res = self._codec.encode(response)
        return res, response, (msg if msg else response)

    def _prep_response(self, msg: CoAPMessage) -> CoAPMessage:
        """
        Prepares CoAP response meessage based on the request.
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
        Extracts and returns request path from CoAP options.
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

    def _handle_invalid_request(
        self, msg: CoAPMessage | None, code: int, payload: str, type: CoAPType = CoAPType.ACK
    ):
        """
        Generates a CoAP error response message.
        """
        version = msg.header_info.version if msg else 1
        token_len = msg.header_info.token_length if msg else 0
        message_id = msg.message_id if msg else 0
        token = msg.token if msg else b""

        header_info = CoAPHeaderInfo(
            version=version,
            message_type=type,
            token_length=token_len,
        )
        return CoAPMessage(
            header_info=header_info,
            code=code,
            message_id=message_id,
            token=token,
            payload=payload.encode("utf-8"),
        )
