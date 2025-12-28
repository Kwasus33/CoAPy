from dataclasses import dataclass
import enum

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
    message_type: int
    token_length: int


@dataclass
class CoAPMessage:
    header: CoAPHeaderInfo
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


class CoAPCodec:

    def __init__(self) -> None:
        self._header_factory = HeaderInfoFactory()

    def decode(self, data: bytes) -> CoAPMessage:
        if len(data) < 4:
            raise ValueError("Data too short to decode CoAP message.")

        header = self._header_factory.extract(data)

        return CoAPMessage(header=header, code=1, message_id=1)
