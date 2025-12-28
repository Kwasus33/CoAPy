from dataclasses import dataclass
from typing import Tuple, Final
import enum
import struct

from .exceptions import PacketLengthError, HeaderTokenError
from .decorators import bit_field


class CoAPType(enum.Enum):
    CON = 0
    NON = 1
    ACK = 2
    RST = 3

class CoAPMethod(enum.Enum):
    EMPTY = 0
    GET = 1
    POST = 2
    PUT = 3
    DELETE = 4

@dataclass(frozen=True)
class CoAPHeaderInfo:
    __slots__ = ('version', 'message_type', 'token_length')
    version: int
    message_type: CoAPType
    token_length: int


@dataclass
class CoAPMessage:
    __slots__ = ('header_info', 'code', 'message_id', 'token', 'payload')
    header_info: CoAPHeaderInfo
    code: int
    message_id: int
    token: bytes = b''
    payload: bytes = b''


class HeaderInfoFactory:
    def extract(self, data: bytes) -> CoAPHeaderInfo:
        if len(data) < 1:
            raise ValueError("Data too short to extract CoAP header.")

        byte: int = data[0]
        return CoAPHeaderInfo(
            version=self._version(byte),
            message_type=CoAPType(self._message_type(byte)),
            token_length=self._token_length(byte)
        )

    @bit_field(shift=6, mask=0x03, validator=lambda x: x == 1, error_msg="Unsupported CoAP version")
    def _version(self, _byte: int) -> int: pass

    @bit_field(shift=4, mask=0x03)
    def _message_type(self, _byte: int) -> int: pass

    @bit_field(shift=0, mask=0x0F, validator=lambda x: x <= 8, error_msg="Invalid token length")
    def _token_length(self, _byte: int) -> int: pass


class HeaderSerializer:
    def serialize_first_byte(self, header: CoAPHeaderInfo) -> int:
        if header.token_length > 8:
            raise HeaderTokenError(f"Token too long: {header.token_length}")
        
        return (header.version << 6) | (header.message_type.value << 4) | header.token_length

class TokenHandler:
    def extract(self, data: bytes, token_length: int, current_index: int) -> Tuple[bytes, int]:
        if token_length == 0:
            return b'', current_index

        end_index = current_index + token_length
        if len(data) < end_index:
            raise PacketLengthError(f"Packet length too short for declared length {token_length}")
        
        token = data[current_index:end_index]
        return token, end_index



class PayloadHandler:
    MARKER: Final[bytes] = b'\xFF'

    def extract(self, data: bytes, current_index: int) -> bytes:
        try:
            marker_index: int = data.find(self.MARKER, current_index)
            if marker_index != -1:
                return data[marker_index + 1:]
        except Exception:
            # no payload
            pass
        return b''

    def pack(self, payload: bytes) -> bytes:
        return (self.MARKER + payload) if payload else b''


class CoAPCodec:
    _STRUCT_MSG_ID = struct.Struct('!H')
    _STRUCT_HEADER = struct.Struct('!BBH')

    def __init__(self) -> None:
        self._header_factory: HeaderInfoFactory = HeaderInfoFactory()
        self._header_serializer: HeaderSerializer = HeaderSerializer()
        self._token_handler: TokenHandler = TokenHandler()
        self._payload_handler: PayloadHandler = PayloadHandler()

    def decode(self, data: bytes) -> CoAPMessage:
        if len(data) < 4:
            raise ValueError("Data too short to decode CoAP message.")

        header_info: CoAPHeaderInfo = self._header_factory.extract(data)

        code: int = data[1]
        message_id: int = self._STRUCT_MSG_ID.unpack("!H", data[2:4])[0]

        current_index: int = 4
        token, index_after_token = self._token_handler.extract(
            data,
            header_info.token_length,
            current_index
        )

        payload: bytes = self._payload_handler.extract(data, index_after_token)

        return CoAPMessage(
            header_info=header_info,
            code=code,
            message_id=message_id,
            token=token,
            payload=payload,
        )

    def encode(self, msg: CoAPMessage) -> bytes:
        first_byte: int = self._header_serializer.serialize_first_byte(msg.header_info)

        header_bytes: bytes = self._STRUCT_HEADER.pack("!BBH", first_byte, msg.code, msg.message_id)

        packet: bytes = header_bytes + msg.token

        packet += self._payload_handler.pack(msg.payload)

        return packet
