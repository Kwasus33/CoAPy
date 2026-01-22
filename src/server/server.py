import asyncio
import signal
from types import TracebackType

from src.datagram.codec import (
    CoAPCodec,
    CoAPHeaderInfo,
    CoAPMessage,
    CoAPMethod,
    CoAPType,
)
from src.utils.constant import COAP_PORT, LOCALHOST
from src.utils.logger import logger
from src.utils.exceptions import CoAPBaseException
from .resources.resource import Resource
from .router import Router


class CoAPServerProtocol(asyncio.DatagramProtocol):
    """
    Datagram protocol handler for asyncio. Creates connection between UDP and our server.
    """

    def __init__(self, server: "CoAPServer") -> None:
        """
        Connects protocol to the server instance.
        """
        self.server = server
        self.transport: asyncio.DatagramTransport | None = None

    def connection_made(self, transport: asyncio.DatagramTransport) -> None:
        """
        Callback for when connection is made. We store the transport for later use.
        """
        self.transport = transport

    def datagram_received(self, data: bytes, addr: tuple[str, int]) -> None:
        """
        Main callback for when datagram is received. For every incoming packet we create a separate task to handle it.
        """
        if self.transport:
            asyncio.create_task(self.server.process_request(data, addr, self.transport))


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
        self._stop_event = asyncio.Event()
        self._transport: asyncio.DatagramTransport | None = None

        self._executor = None
        self._sock = None

        self._codec = CoAPCodec()
        self._router = Router()
        self._send_lock = asyncio.Lock()

    async def start(self) -> None:
        """
        Starts CoAP server's main loop.
        """
        loop = asyncio.get_running_loop()

        self._transport, _ = await loop.create_datagram_endpoint(
            lambda: CoAPServerProtocol(self), local_addr=(self._host, self._port)
        )

        logger.info(f"CoAP Server listening on {self._host}:{self._port}")
        self._register_signals(loop)

        await self._stop_event.wait()
        self.stop()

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
        if not self._stop_event.is_set():
            self._stop_event.set()

        if self._transport:
            self._transport.close()
            self._transport = None
            logger.info("Server stopped.")

    async def process_request(
        self, data: bytes, addr: tuple[str, int], transport: asyncio.DatagramTransport
    ) -> None:
        """
        Callback to send response once the request handling is done.
        """
        try:
            msg: CoAPMessage = self._codec.decode(data)
            logger.info(f"Parsed: {msg} from {addr}")

            response_msg: CoAPMessage = await self._prep_response(msg)
            response: bytes = self._codec.encode(response_msg)

            if response:
                async with self._send_lock:
                    transport.sendto(response, addr)
                logger.info(f"Sent response: {response_msg} to {addr}")

        except CoAPBaseException as e:
            logger.error(f"CoAP error: {e}")
        except Exception as e:
            logger.exception(f"Unexpected error: {e}")

    async def _prep_response(self, msg: CoAPMessage) -> CoAPMessage:
        """
        Prepares CoAP response meessage based on the request.
        """
        path = self._extract_path(msg)
        resource: Resource | None = self._router.resolve(path)
        if not resource:
            return self._handle_invalid_request(msg, 132, "Not Found")

        method = CoAPMethod(msg.code)
        if method is CoAPMethod.GET:
            return await resource.handle_get(msg)
        if method is CoAPMethod.POST:
            return await resource.handle_post(msg)
        if method is CoAPMethod.PUT:
            return await resource.handle_put(msg)
        if method is CoAPMethod.DELETE:
            return await resource.handle_delete(msg)

        return self._handle_invalid_request(msg, 133, "Method Not Allowed")

    def _extract_path(self, msg: CoAPMessage) -> str:
        """
        Extracts and returns request path from CoAP options.
        """
        parts = msg.options.get(11, [])
        return "/" + "/".join(p.decode("utf-8") for p in parts)

    def _register_signals(self, loop: asyncio.AbstractEventLoop) -> None:
        """
        Registers common shutdown signals.
        """
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(
                sig, lambda: asyncio.create_task(self._handle_signal(sig))
            )

    async def _handle_signal(self, signum: int) -> None:
        """
        Logs the signal then shuts down the server.
        """
        logger.info(f"Got signal {signum}. Stopping the server...")
        self._stop_event.set()

    def _handle_invalid_request(
        self, msg: CoAPMessage, code: int, payload: str
    ) -> CoAPMessage:
        """
        Generates a CoAP error response message.
        """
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
