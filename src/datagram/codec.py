import logging
import struct
from dataclasses import dataclass
from enum import Enum
from typing import Final

from src.utils.constant import (
    HEADER_SIZE,
    MAX_TOKEN_LENGTH,
    TOKEN_LENGTH_MASK,
    TYPE_SHIFT,
    VERSION_SHIFT,
)
from src.utils.constant import (
    MARKER as _MARKER,
)
from src.utils.exceptions import HeaderTokenError, PacketLengthError

from .decorators import bit_field
from .options import OptionHandler

logger = logging.getLogger(__name__)


class CoAPType(Enum):
    """
    CoAP Message Types:
        Request:
            0 (CON) Confirmable - Confirmable message, requires ack.
            1 (NON) Non-confirmable - Non-confirmable message, does not require ack.
        Response:
            2 (ACK) Acknowledgement - Acknowledgement message. Response to CON.
            3 (RST) Reset - Reset message. Indicates error.
    """

    CON = 0
    NON = 1
    ACK = 2
    RST = 3


class CoAPMethod(Enum):
    """
    CoAP Method Codes, basically mapped and optimized HTTP methods.
    """

    EMPTY = 0
    GET = 1
    POST = 2
    PUT = 3
    DELETE = 4


@dataclass(frozen=True, slots=True)
class CoAPHeaderInfo:
    """
    Header of every CoAP packet structure. Contains:
        :version: Indicates the CoAP version number
        :message_type: Describes the datagram's message type for the two message type context of Request and Response.
        :token_length: Indicates the length of the variable-length Token field
    """

    version: int
    message_type: CoAPType
    token_length: int


@dataclass(slots=True)
class CoAPMessage:
    """
    Represents whole CoAP packet's structure. Main data model passed around the system.\
    CoAP Datagram fixed-size header includes: header_info, code, message_id - those are mandatory in all CoAP Datagrams:
        :heade_info: Contains version, type, token length
        :code: Defines request/response code (in format class.code), e.g. 1 -> 0.01 (class METHOD 0.XX, code GET 1)
        :message_id: Used to detect message duplication and to match messages of type acknowledgement/reset\
            to messages of type confirmable/non-confirmable.
        :token: Every request carries a token (but it may be zero length).\
            The server must echo every token value without any modification back to the client in the corresponding response.
        :option: options passed in format - option delta, option length, option delta extended, option length extended, option value
        :payload: message payload, any bytes after token and options, prefixed by the one-byte "payload marker"
    """

    header_info: CoAPHeaderInfo
    code: int
    message_id: int
    token: bytes = b""
    options: dict[int, list[bytes]] = None
    payload: bytes = b""

    def __post_init__(self) -> None:
        """
        Set default options dict if not provided.
        """
        if self.options is None:
            object.__setattr__(self, "options", {})

    # so far operates only on 0.XX ('METHOD') class codes: GET, POST, PUT, DELETE
    # TODO: add codes handling for class 'Success: 2.XX', future improvements - Client Error: 4.XX, Server error: 5.XX
    @property
    def formatted_code(self) -> str:
        """
        Returns CoAP code in readable format.
        """
        try:
            return CoAPMethod(self.code).name
        except ValueError:
            pass

        msg_class = self.code >> 5
        msg_detail = self.code & 0x1F

        return f"{msg_class}.{msg_detail:02d}"

    def __str__(self) -> str:
        """
        Returns a readable and accessible string representation of the CoAP message for logs and debugging.
        """
        token_str = f"0x{self.token.hex()}" if self.token else "None"

        msg_id_str = f"0x{self.message_id:04X}"

        options_str = f"{len(self.options)} options" if self.options else "No options"

        payload_info = f"{len(self.payload)}B"
        if self.payload:
            try:
                preview = self.payload.decode("utf-8")
                # if len(preview) > 15:
                #     preview = preview[:15] + "..."
                payload_info += f" '{preview}'"
            except UnicodeDecodeError:
                # payload_info += f" 0x{self.payload[:4].hex()}..."
                payload_info += f" 0x{self.payload.hex()}..."

        return (
            f"<CoAPMsg "
            f"Type={self.header_info.message_type.name}, "
            f"Code={self.formatted_code}, "
            f"ID={msg_id_str}, "
            f"Token={token_str}, "
            f"Options={options_str} "
            f"Payload={payload_info}>"
        )


class HeaderInfoFactory:
    """
    Extracts CoAP header information from raw bytes.
    """

    def extract(self, data: bytes) -> CoAPHeaderInfo:
        """
        Extracts CoAP header info from raw data bytes.
        """
        if len(data) < 1:
            logger.error("Data too short to extract CoAP header. :c")
            raise ValueError("Data too short to extract CoAP header.")

        byte: int = data[0]
        logger.debug(f"Parsing Header Byte: {bin(byte)}")

        return CoAPHeaderInfo(
            version=self._version(byte),
            message_type=CoAPType(self._message_type(byte)),
            token_length=self._token_length(byte),
        )

    @bit_field(
        shift=VERSION_SHIFT,
        mask=0x03,
        validator=lambda x: x == 1,
        error_msg="Unsupported CoAP version",
    )
    def _version(self, _byte: int) -> int:
        """
        Extracts CoAP version from the header byte using bitwise operations.
        """
        pass

    @bit_field(shift=TYPE_SHIFT, mask=0x03)
    def _message_type(self, _byte: int) -> int:
        """
        Extracts CoAP message type from the header byte using bitwise operations.
        """
        pass

    @bit_field(
        shift=0,
        mask=TOKEN_LENGTH_MASK,
        validator=lambda x: x <= 8,
        error_msg="Invalid token length",
    )
    def _token_length(self, _byte: int) -> int:
        """
        Extracts token length from the header byte using bitwise operations.
        """
        pass


class HeaderSerializer:
    """
    Packs CoAP header into raw bytes.
    """

    def serialize_first_byte(self, header: CoAPHeaderInfo) -> int:
        """
        Serializes CoAP header info into the first byte.
        """
        if header.token_length > MAX_TOKEN_LENGTH:
            raise HeaderTokenError(f"Token too long: {header.token_length}")

        # connects bit values into one byte with bitwise OR
        return (
            (header.version << VERSION_SHIFT)
            | (header.message_type.value << TYPE_SHIFT)
            | header.token_length
        )


class TokenHandler:
    """
    Extracts and process Message Token, used for message's correlation.
    """

    def extract(
        self, data: bytes, token_length: int, current_index: int
    ) -> tuple[bytes, int]:
        """
        Extracts token from the data stream.
        """
        if token_length == 0:
            return b"", current_index

        end_index = current_index + token_length
        if len(data) < end_index:
            logger.error(
                f"Not enough data for token. Needed {token_length}, has {len(data) - current_index} :c"
            )
            raise PacketLengthError(
                f"Packet length too short for declared length {token_length}"
            )

        token = data[current_index:end_index]
        logger.debug(f"Extracted token: 0x{token.hex()}")
        return token, end_index


class PayloadHandler:
    """
    Handler for the payload and its marker. RFC 7252 enforces one-byte marker, this class handles it.
    """

    MARKER: Final[bytes] = _MARKER

    def extract(self, data: bytes, current_index: int) -> bytes:
        """
        extracts payload from data stream, starting from index in current_index.
        First, it looks for payload marker, if its found, it extracts the payload after it.
        If no marker is found, it returns empty bytes.
        """
        try:
            marker_index: int = data.find(self.MARKER, current_index)
            if marker_index != -1:
                if marker_index == len(data) - 1:
                    raise PacketLengthError(
                        "Payload marker found but no payload present."
                    )
                return data[marker_index + 1 :]
        except Exception as e:
            # no payload
            if isinstance(e, PacketLengthError):
                raise e
            pass
        return b""

    def pack(self, payload: bytes) -> bytes:
        return (self.MARKER + payload) if payload else b""


class CoAPCodec:
    """
    Main Codec for CoAP. Handles encoding and decoding of CoAP messages.
    Uses helper handlers for specific tasks and parts of the message.
    """

    _STRUCT_MSG_ID = struct.Struct("!H")
    _STRUCT_HEADER = struct.Struct("!BBH")

    def __init__(self) -> None:
        self._header_factory = HeaderInfoFactory()
        self._header_serializer = HeaderSerializer()
        self._token_handler = TokenHandler()
        self._payload_handler = PayloadHandler()
        self._option_handler = OptionHandler()

    def decode(self, data: bytes) -> CoAPMessage:
        """
        Decodes raw datagram into CoAPMessage.
        """
        logger.debug(f"Decoding packet, length: {len(data)} bytes")

        if len(data) < HEADER_SIZE:
            logger.error("Data too short (<4 bytes) :c")
            raise PacketLengthError(
                "Data too short to decode CoAP message (min 4 bytes)."
            )

        header_info: CoAPHeaderInfo = self._header_factory.extract(data)

        code: int = data[1]
        message_id: int = self._STRUCT_MSG_ID.unpack(data[2:4])[0]

        current_index: int = HEADER_SIZE
        token, index_after_token = self._token_handler.extract(
            data, header_info.token_length, current_index
        )

        options, index_after_options = self._option_handler.extract(
            data, index_after_token
        )

        payload: bytes = self._payload_handler.extract(data, index_after_options)

        msg = CoAPMessage(
            header_info=header_info,
            code=code,
            message_id=message_id,
            token=token,
            options=options,
            payload=payload,
        )
        logger.debug(f"Decoded message: {msg}")
        return msg

    def encode(self, msg: CoAPMessage) -> bytes:
        """
        Encodes CoAPMessage to raw bytes seq ready for transmission.
        """
        if len(msg.token) != msg.header_info.token_length:
            logger.error(
                f"Token missmatch: header: {msg.header_info.token_length}, actual: {len(msg.token)} :c"
            )
            raise ValueError(
                "Token length does not match header information.",
                f"declared: {msg.header_info.token_length}, actual: {len(msg.token)}",
            )

        first_byte: int = self._header_serializer.serialize_first_byte(msg.header_info)

        header_bytes: bytes = self._STRUCT_HEADER.pack(
            first_byte, msg.code, msg.message_id
        )

        packet: bytes = header_bytes + msg.token

        if msg.options:
            packet += self._option_handler.pack(msg.options)

        packet += self._payload_handler.pack(msg.payload)

        logger.debug(f"Encoded packet {msg} into {len(packet)} bytes")
        return packet
