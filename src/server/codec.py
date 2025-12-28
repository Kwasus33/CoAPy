from dataclasses import dataclass
from typing import Tuple
import enum
import struct

from .exceptions import PacketLengthError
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
    version: int
    message_type: CoAPType
    token_length: int


@dataclass
class CoAPMessage:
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


class TokenHandler:
    def extract(data: bytes, token_length: int, current_index: int) -> Tuple[bytes, int]:
        if token_length == 0:
            return b'', current_index

        end_index = current_index + token_length
        if len(data) < end_index:
            raise PacketLengthError(f"Packet length too short for declared length {token_length}")
        
        token = data[current_index:end_index]
        return token, end_index



class PayloadHandler:
    def extract(data: bytes, current_index: int) -> bytes:
        return 0

class CoAPCodec:

    def __init__(self) -> None:
        self._header_factory = HeaderInfoFactory()
        self._token_handler = TokenHandler()
        self._payload_handler = PayloadHandler()

    def decode(self, data: bytes) -> CoAPMessage:
        if len(data) < 4:
            raise ValueError("Data too short to decode CoAP message.")

        header_info: CoAPHeaderInfo = self._header_factory.extract(data)

        code = data[1]
        message_id = struct.unpack("!H", data[2:4])[0]

        current_index: int = 4
        token, index_after_token = self._token_handler.extract(
            data,
            header_info.token_length,
            current_index
        )

        payload = self._payload_handler.extract(data, index_after_token)

        return CoAPMessage(
            header_info=header_info,
            code=code,
            message_id=message_id,
            token=token,
            payload=payload,
        )
