from typing import Tuple, Final, List, Dict
from dataclasses import dataclass
import struct
import enum

from .exceptions import PacketLengthError, HeaderTokenError
from .options import OptionHandler
from .constant import MARKER as _MARKER
from .decorators import bit_field


class CoAPType(enum.Enum):
    CON = 0
    NON = 1
    ACK = 2
    RST = 3

class CoAPMethod(enum.Enum):
    EMPTY   = 0
    GET     = 1
    POST    = 2
    PUT     = 3
    DELETE  = 4

@dataclass(frozen=True, slots=True)
class CoAPHeaderInfo:
    version:        int
    message_type:   CoAPType
    token_length:   int


@dataclass(slots=True)
class CoAPMessage:
    header_info:    CoAPHeaderInfo
    code:           int
    message_id:     int
    token:          bytes = b''
    options:        Dict[int, List[bytes]] = None
    payload:        bytes = b''

    def __post_init__(self) -> None:
        if self.options is None:
            object.__setattr__(self, 'options', {})

    @property
    def formatted_code(self) -> str:
        try:
            return CoAPMethod(self.code).name
        except ValueError:
            pass
        
        msg_class = self.code >> 5
        msg_detail = self.code & 0x1F
        
        return f"{msg_class}.{msg_detail:02d}"

    def __str__(self) -> str:
        token_str = f"0x{self.token.hex()}" if self.token else "None"
        
        msg_id_str = f"0x{self.message_id:04X}"

        options_str = f"{len(self.options)} options" if self.options else "No options"
        
        payload_info = f"{len(self.payload)}B"
        if self.payload:
            try:
                preview = self.payload.decode('utf-8')
                if len(preview) > 15:
                    preview = preview[:15] + "..."
                payload_info += f" '{preview}'"
            except UnicodeDecodeError:
                payload_info += f" 0x{self.payload[:4].hex()}..."

        return (
            f"<CoAPMsg "
            f"Type={self.header_info.message_type.name}, "
            f"Code={self.formatted_code}, "
            f"ID={msg_id_str}, "
            f"Token={token_str}, "
            f"Options={options_str}"
            f"Payload={payload_info}>"
        )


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
    MARKER: Final[bytes] = _MARKER

    def extract(self, data: bytes, current_index: int) -> bytes:
        try:
            marker_index: int = data.find(self.MARKER, current_index)
            if marker_index != -1:
                if marker_index == len(data) - 1:
                    raise PacketLengthError("Payload marker found but no payload present.")
                return data[marker_index + 1:]
        except Exception as e:
            # no payload
            if isinstance(e, PacketLengthError):
                raise e
            pass
        return b''

    def pack(self, payload: bytes) -> bytes:
        return (self.MARKER + payload) if payload else b''


class CoAPCodec:
    _STRUCT_MSG_ID = struct.Struct('!H')
    _STRUCT_HEADER = struct.Struct('!BBH')

    def __init__(self) -> None:
        self._header_factory     = HeaderInfoFactory()
        self._header_serializer  = HeaderSerializer()
        self._token_handler      = TokenHandler()
        self._payload_handler    = PayloadHandler()
        self._option_handler     = OptionHandler()

    def decode(self, data: bytes) -> CoAPMessage:
        if len(data) < 4:
            raise PacketLengthError("Data too short to decode CoAP message (min 4 bytes).")

        header_info: CoAPHeaderInfo = self._header_factory.extract(data)

        code: int = data[1]
        message_id: int = self._STRUCT_MSG_ID.unpack(data[2:4])[0]

        current_index: int = 4
        token, index_after_token = self._token_handler.extract(
            data,
            header_info.token_length,
            current_index
        )

        options, index_after_options = self._option_handler.extract(data, index_after_token)

        payload: bytes = self._payload_handler.extract(data, index_after_options)

        return CoAPMessage(
            header_info=header_info,
            code=code,
            message_id=message_id,
            token=token,
            options=options,
            payload=payload,
        )

    def encode(self, msg: CoAPMessage) -> bytes:
        if len(msg.token) != msg.header_info.token_length:
            raise ValueError(
                f"Token length does not match header information.",
                f"declared: {msg.header_info.token_length}, actual: {len(msg.token)}"
            )

        first_byte: int = self._header_serializer.serialize_first_byte(msg.header_info)

        header_bytes: bytes = self._STRUCT_HEADER.pack(first_byte, msg.code, msg.message_id)

        packet: bytes = header_bytes + msg.token

        if msg.options:
            packet += self._option_handler.pack(msg.options)

        packet += self._payload_handler.pack(msg.payload)

        return packet
