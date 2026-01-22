from typing import Final

# Network config
LOCALHOST: Final[str] = "0.0.0.0"
COAP_PORT: Final[int] = 5683
BUFFER_SIZE: Final[int] = 2048
SOCKET_TIMEOUT: Final[float] = 1.0

# Logging
LOGGER_NAME: Final[str] = "[CoAPServer]"

# Header size (fixed 4 bytes)
HEADER_SIZE: Final[int] = 4

# Bit shifts for header parsing
VERSION_SHIFT: Final[int] = 6
TYPE_SHIFT: Final[int] = 4

# Masks for bit operations
TOKEN_LENGTH_MASK: Final[int] = 0x0F

# Maximum token length (fixed 8 bytes)
MAX_TOKEN_LENGTH: Final[int] = 8

# Payload marker
MARKER: Final[bytes] = b"\xff"

# Initial timeout in seconds for CON message acknowledgment
ACK_TIMEOUT: Final[float] = 2.0

# Multiplier for initial timeout randomization
ACK_RANDOM_FACTOR: Final[float] = 1.5

# Maximum number of retransmission attempts
MAX_RETRANSMIT: Final[int] = 4
