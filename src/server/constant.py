from typing import Final


LOCALHOST:      Final[str] = "0.0.0.0"

COAP_PORT:      Final[int] = 5683

BUFFER_SIZE:    Final[int] = 2048

SOCKET_TIMEOUT: Final[float] = 1.0

LOGGER_NAME:    Final[str] = "[CoAPServer]"

MARKER:         Final[bytes] = b'\xFF'
