from collections import defaultdict
from typing import Tuple
import struct

from .constant import MARKER
from .exceptions import DeltaEncodingError
from .decorators import bit_field

class DeltaEncoder:

    def __init__(self) -> None:
        self._option_bytes: defaultdict[int, list] = defaultdict(list)

        self._delta_sum: int = 0
        self._cursor: int = 0

    def extract(self, data: bytes):
        while self._cursor < len(data):
            byte: int = data[self._cursor]

            if byte == MARKER:
                # payload starts
                break

            delta, length = self._encode_byte(byte)
            
            self._cursor += 1
            match length:
                case 13:
                    data[self._cursor] += 13
                case 14:
                    number = struct.pack("!H", data[self._cursor] + data[self._cursor + 1])
                    self._cursor += 1
                    number += 269
                case 15:
                    raise DeltaEncodingError("Reserved for marker payload")

    def _read_extended_value(self, initial_value: int, data: bytes, cursor: int) -> Tuple[int, int]:
        return 0, 0
            
    def _encode_byte(self, byte: int) -> Tuple[int, int]:
        return self._encode_delta(byte), self._encode_length(byte)

    @bit_field(shift=4, mask=0x0F)
    def _encode_delta(self, byte: int) -> int:
        pass

    @bit_field(shift=0, mask=0x0F)
    def _encode_length(self, byte: int) -> int:
        pass