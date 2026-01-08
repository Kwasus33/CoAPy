import pytest

from src.server.exceptions import DeltaEncodingError, PacketLengthError
from src.server.options import OptionHandler


@pytest.fixture
def handler():
    return OptionHandler()

def test_extract_single_option(handler):
    # opt  nr 11 (Uri-Path), len 1, value b'a'
    # Header: Delta=11 (0xB), Len=1 (0x1) -> 0xB1
    data = b'\xB1\x61'
    
    options, cursor = handler.extract(data, current_index=0)
    
    assert 11 in options
    assert options[11] == [b'a']
    assert cursor == 2

def test_extract_multiple_options_delta_encoding(handler):
    # i want: Uri-Path(11)="a", Uri-Path(11)="b" (path /a/b)
    # 1. opt 11: delta 11 (0xB), len 1 -> 0xB1, val 'a' (0x61)
    # 2. opt 11: delta 0 (bo 11-11=0), len 1 -> 0x01, val 'b' (0x62)
    data = b'\xB1\x61\x01\x62'
    
    options, cursor = handler.extract(data)
    
    assert len(options[11]) == 2
    assert options[11][0] == b'a'
    assert options[11][1] == b'b'

def test_extract_stops_at_payload_marker(handler):
    # opt 11="a", then marker 0xFF, then payload "data"
    data = b'\xB1\x61\xFF\x01\x02'
    
    options, cursor = handler.extract(data)
    
    assert 11 in options
    assert data[cursor] == 0xFF 
    assert cursor == 2


def test_extract_extended_delta_13(handler):
    # i want opt no 20.
    # 20 > 12, we use delta=13
    # header delta: 13 (0xD). header len: 0. -> bajt 0xD0.
    # extended delta val: 20 - 13 = 7. -> bajt 0x07.
    # opt no: 13 + 7 = 20.
    data = b'\xD0\x07'
    
    options, cursor = handler.extract(data)
    
    assert 20 in options
    assert options[20] == [b''] # Długość 0

def test_extract_extended_delta_14(handler):
    # i want no 300.
    # 300 > 268, so use delta=14 (2 bytes extension).
    # header delta: 14 (0xE). header len: 0. -> byte 0xE0.
    # extended delta val: 300 - 269 = 31. -> bytes 0x00 0x1F (Big Endian).
    data = b'\xE0\x00\x1F'
    
    options, cursor = handler.extract(data)
    
    assert 300 in options

def test_extract_extended_length_13(handler):
    # opt no 1, length 20.
    # delta 1. length 13 (0xD). -> byte 0x1D.
    # extended length val: 20 - 13 = 7. -> byte 0x07.
    # value: 20 bytes 'x'.
    payload = b'x' * 20
    data = b'\x1D\x07' + payload
    
    options, cursor = handler.extract(data)
    
    assert options[1] == [payload]
    assert len(options[1][0]) == 20

def test_raises_on_truncated_header(handler):
    # only header byte, lacks message
    # delta 1, len 1, but no data
    data = b'\x11'
    with pytest.raises(PacketLengthError):
        handler.extract(data)

def test_raises_on_truncated_extended_delta_13(handler):
    # delta 13 (requires 1 byte), but end of packet
    data = b'\xD0' 
    with pytest.raises(PacketLengthError, match="Truncated extended option"):
        handler.extract(data)

def test_raises_on_truncated_extended_delta_14(handler):
    # delta 14 (requires 2 bytes), but only one is present
    data = b'\xE0\x00'
    with pytest.raises(PacketLengthError, match="Truncated extended option"):
        handler.extract(data)

def test_raises_on_reserved_15(handler):
    # delta 15 (0xF) is reserved for marker (0xFF), 
    # but for example we have 0xF0 (delta 15, length 0), which isnt marker
    data = b'\xF0'
    with pytest.raises(DeltaEncodingError):
        handler.extract(data)

def test_pack_single_option(handler):
    options = {
        11: [b'a']
    }
    packed = handler.pack(options)
    # delta 11, len 1, val 'a'
    expected = b'\xB1\x61'
    assert packed == expected

def test_pack_extended(handler):
    options = {
        20: [b'a little longer']
    }
    packed = handler.pack(options)
    # delta 13, len 5
    expected = b'\xDD\x07\x02a little longer'
    assert packed == expected

def test__pack_more_extended(handler):
    options = {
        300: [b'very long']
    }
    packed = handler.pack(options)
    # delta 14, len 5
    expected = b'\xE9\x00\x1Fvery long'
    assert packed == expected

def test_pack_multiple_options(handler):
    options = {
        11: [b'a', b'b'],
        15: [b'blyblyblybly']
    }
    packed = handler.pack(options)
    # opt 11: delta 11, len 1, val 'a'
    # opt 11: delta 0, len 1, val 'b'
    # opt 15: delta 4, len 5, val 'blyblyblybly'
    expected = b'\xB1\x61\x01\x62\x4Cblyblyblybly'
    assert packed == expected
