import pytest

from src.server.codec import (
    CoAPCodec,
    CoAPHeaderInfo,
    CoAPMessage,
    CoAPType,
    HeaderInfoFactory,
    HeaderSerializer,
    PayloadHandler,
    TokenHandler,
)
from src.server.decorators import bit_field
from src.server.exceptions import (
    BitFieldValidationError,
    HeaderTokenError,
    PacketLengthError,
)


@pytest.fixture
def codec():
    return CoAPCodec()


def test_factory_extracts_valid_header():
    factory = HeaderInfoFactory()
    # 0x45 = 01 (Ver=1) 00 (CON) 0101 (TKL=5)
    data = b'\x45' 
    header = factory.extract(data)
    
    assert header.version == 1
    assert header.message_type == CoAPType.CON
    assert header.token_length == 5

def test_factory_raises_on_invalid_version():
    factory = HeaderInfoFactory()
    # 0x85 = 10 (Ver=2) ...
    data = b'\x85'
    
    with pytest.raises(BitFieldValidationError) as exc:
        factory.extract(data)
    assert "Unsupported CoAP version" in str(exc.value)

def test_factory_raises_on_invalid_token_length():
    factory = HeaderInfoFactory()
    # 0x4F = ... 1111 (TKL=15, max is 8)
    data = b'\x4F'
    
    with pytest.raises(BitFieldValidationError) as exc:
        factory.extract(data)
    assert "Invalid token length" in str(exc.value)


def test_header_serializer_valid():
    serializer = HeaderSerializer()
    header = CoAPHeaderInfo(version=1, message_type=CoAPType.CON, token_length=4)
    first_byte = serializer.serialize_first_byte(header)
    assert first_byte == 0x44  # 01 (Ver=1) 00 (CON) 0100 (TKL=4)

def test_header_serializer_invalid_token_length():
    serializer = HeaderSerializer()
    header = CoAPHeaderInfo(version=1, message_type=CoAPType.CON, token_length=9)
    with pytest.raises(HeaderTokenError):
        serializer.serialize_first_byte(header)

def test_bit_field_decorator_valid():
    class TestClass:
        @bit_field(shift=4, mask=0x0F)
        def extract(self, byte: int) -> int:
            pass

    obj = TestClass()
    assert obj.extract(0xF0) == 0x0F

def test_bit_field_decorator_invalid():
    class TestClass:
        @bit_field(shift=4, mask=0x0F, validator=lambda x: x < 5, error_msg="Value too large")
        def extract(self, byte: int) -> int:
            pass

    obj = TestClass()
    with pytest.raises(BitFieldValidationError) as exc:
        obj.extract(0xF0)
    assert "Value too large" in str(exc.value)

def test_token_handler_extracts_token():
    handler = TokenHandler()
    data = b'\x00\x00\x00\x00\xde\xad\xbe\xef'  # Header (4B) + Token (4B)
    token, new_idx = handler.extract(data, token_length=4, current_index=4)
    assert token == b'\xde\xad\xbe\xef'
    assert new_idx == 8

def test_token_handler_raises_on_short_packet():
    handler = TokenHandler()
    data = b'\x00\x00\x00\x00\xde\xad'  # lacks 2 bytes
    with pytest.raises(PacketLengthError):
        handler.extract(data, token_length=4, current_index=4)

def test_payload_handler_finds_marker():
    handler = PayloadHandler()
    data = b'header_stuff\xFFdubai'
    payload = handler.extract(data, current_index=0)
    assert payload == b'dubai'

def test_payload_handler_no_marker_returns_empty():
    handler = PayloadHandler()
    data = b'header_no_marker'
    payload = handler.extract(data, current_index=0)
    assert payload == b''

def test_payload_handler_packs_payload():
    handler = PayloadHandler()
    payload = b'data'
    packed = handler.pack(payload)
    assert packed == b'\xFFdata'

def test_payload_handler_packs_empty_payload():
    handler = PayloadHandler()
    packed = handler.pack(b'')
    assert packed == b''

def test_payload_handler_raises_on_empty_payload_after_marker():
    handler = PayloadHandler()
    data = b'marker_but_payload_empty\xFF' 
    
    with pytest.raises(PacketLengthError) as exc:
        handler.extract(data, current_index=0)
    assert "Payload marker found but no payload present" in str(exc.value)

# --- INTEGRATION TEST: CoAPCodec (Decode) ---

def test_decode_simple_get_request(codec):
    # Ver=1, CON, TKL=0 | Code=1 (GET) | ID=0x1234
    raw_data = b'\x40\x01\x12\x34'
    
    msg = codec.decode(raw_data)
    
    assert msg.header_info.version == 1
    assert msg.header_info.message_type == CoAPType.CON
    assert msg.header_info.token_length == 0
    assert msg.code == 1
    assert msg.message_id == 0x1234
    assert msg.token == b''
    assert msg.payload == b''

def test_decode_response_with_payload(codec):
    # Ver=1, ACK, TKL=2 | Code=69 (2.05 Content) | ID=0xABCD | Token=0x1122 | 0xFF | Payload
    # 0x62 = 01 10 0010 (ACK, TKL=2)
    raw_data = b'\x62\x45\xab\xcd\x11\x22\xffpayload2137'
    
    msg = codec.decode(raw_data)
    
    assert msg.header_info.message_type == CoAPType.ACK
    assert msg.code == 69
    assert msg.message_id == 0xABCD
    assert msg.token == b'\x11\x22'
    assert msg.payload == b'payload2137'

def test_decode_raises_on_empty_data(codec):
    with pytest.raises(PacketLengthError):
        codec.decode(b'')

def test_decode_with_invalid_token_length(codec):
    # Ver=1, CON, TKL=9 (invalid, >8)
    raw_data = b'\x49\x01\x12\x34'
    
    with pytest.raises(BitFieldValidationError, match="Invalid token length"):
        codec.decode(raw_data)

def test_decode_with_partial_payload(codec):
    # Ver=1, ACK, TKL=0 | Code=69 (2.05 Content) | ID=0xABCD | 0xFF | Partial Payload
    raw_data = b'\x60\x45\xab\xcd\xff'
    
    with pytest.raises(PacketLengthError, match="Payload marker found but no payload present"):
        codec.decode(raw_data)

def test_decode_raises_on_isolated_marker(codec):
    raw_data = b'\x40\x01\x00\x01\xFF'
    
    with pytest.raises(PacketLengthError):
        codec.decode(raw_data)

def test_codec_decodes_complex_options(codec):
    # GET /temp
    # 1. header: CON, GET, ID=1234, TKL=0 -> 0x40 0x01 0x12 0x34
    # 2. option: Uri-Path (11) = "temp"
    #    delta 11 (0xB), len 4 (0x4) -> 0xB4
    #    value "temp" -> 0x74 0x65 0x6D 0x70
    # 3. marker: 0xFF
    # 4. payload: "21C"
    
    data = b'\x40\x01\x12\x34' + b'\xB4temp' + b'\xFF21C'
    
    msg = codec.decode(data)
    
    assert msg.code == 1 # GET
    assert 11 in msg.options
    assert msg.options[11][0] == b'temp'
    assert msg.payload == b'21C'

# --- INTEGRATION TEST: CoAPCodec (Encode) ---

def test_encode_simple_message(codec):
    header_info = CoAPHeaderInfo(version=1, message_type=CoAPType.CON, token_length=0)
    msg = CoAPMessage(
        header_info=header_info,
        code=1, # GET
        message_id=0x1234
    )
    
    raw = codec.encode(msg)
    # expect: 0x40 (Header) 0x01 (Code) 0x12 0x34 (ID)
    assert raw == b'\x40\x01\x12\x34'

def test_encode_with_payload_and_token(codec):
    token = b'\xAA\xBB'
    header_info = CoAPHeaderInfo(version=1, message_type=CoAPType.NON, token_length=2)
    msg = CoAPMessage(
        header_info=header_info,
        code=2, # POST
        message_id=9999,
        token=token,
        payload=b'data'
    )
    
    raw = codec.encode(msg)
    
    # manual check
    # byte 0: 01 (Ver) 01 (NON) 0010 (TKL=2) -> 0x52
    assert raw[0] == 0x52
    assert raw[1] == 2 # Code
    # ID 9999 = 0x270F
    assert raw[2] == 0x27
    assert raw[3] == 0x0F
    # Token
    assert raw[4:6] == b'\xAA\xBB'
    # Marker
    assert raw[6] == 0xFF
    # Payload
    assert raw[7:] == b'data'

def test_encode_with_empty_payload(codec):
    header_info = CoAPHeaderInfo(version=1, message_type=CoAPType.NON, token_length=0)
    msg = CoAPMessage(
        header_info=header_info,
        code=2,  # POST
        message_id=0x5678,
        payload=b''
    )
    raw = codec.encode(msg)
    # expect: no payload marker
    assert raw == b'\x50\x02\x56\x78'

def test_encode_raises_on_token_length_mismatch(codec):
    header_info = CoAPHeaderInfo(version=1, message_type=CoAPType.CON, token_length=4)
    msg = CoAPMessage(
        header_info=header_info,
        code=1,
        message_id=100,
        token=b''
    )

    with pytest.raises(ValueError) as exc:
        codec.encode(msg)
    assert "Token length does not match header information" in str(exc.value)

# --- TESTS: ROUNDTRIP ---

def test_codec_roundtrip(codec):
    original_msg = CoAPMessage(
        header_info=CoAPHeaderInfo(1, CoAPType.ACK, 4),
        code=69,
        message_id=12345,
        token=b'\x01\x02\x03\x04',
        payload=b'Bo z olowiem nie ma zartow poww'
    )
    
    raw_bytes = codec.encode(original_msg)
    
    decoded_msg = codec.decode(raw_bytes)
    
    assert decoded_msg.header_info == original_msg.header_info
    assert decoded_msg.code == original_msg.code
    assert decoded_msg.message_id == original_msg.message_id
    assert decoded_msg.token == original_msg.token
    assert decoded_msg.payload == original_msg.payload

def test_roundtrip_with_large_payload(codec):
    payload = b'a' * 1024  # 1KB payload
    original_msg = CoAPMessage(
        header_info=CoAPHeaderInfo(1, CoAPType.CON, 0),
        code=3,  # PUT
        message_id=0x4321,
        payload=payload
    )
    raw_bytes = codec.encode(original_msg)
    decoded_msg = codec.decode(raw_bytes)
    assert decoded_msg.payload == payload
