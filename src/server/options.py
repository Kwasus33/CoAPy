from typing import Tuple, List, Dict
from collections import defaultdict
import struct


from .exceptions import DeltaEncodingError, PacketLengthError
from .decorators import bit_field
from .constant import MARKER

class OptionHandler:
    
    def extract(
            self,
            data: bytes,
            current_index: int = 0
        ) -> Tuple[defaultdict[int, List[bytes]], int]:

        option_bytes: defaultdict[int, List[bytes]] = defaultdict(list)

        delta_sum: int = 0
        cursor: int = current_index

        while cursor < len(data):
            byte: int = data[cursor]

            if byte == MARKER[0]:
                # payload starts
                break

            delta, length = self._encode_byte(byte)
            cursor += 1
            
            # extended delta
            new_delta, cursor = self._read_extended_value(delta, data, cursor)

            delta_sum += new_delta

            # extended length
            new_length, cursor = self._read_extended_value(length, data, cursor)

            end_value_index = cursor + new_length
            if len(data) < end_value_index:
                raise PacketLengthError(f"Option value truncated for opt no {delta_sum}")
            
            option_value = data[cursor:end_value_index]
            option_bytes[delta_sum].append(option_value)

            cursor = end_value_index
        
        return dict(option_bytes), cursor
    
    def pack(
            self, options: Dict[int, List[bytes]]
        ) -> bytes:
        """
        Packs options into bytes using delta encoding.
        """
        
        if not options: 
            return b''
    
        buffer = bytearray()
        last_option_num = 0

        sorted_option_nums = sorted(options.keys())

        for option_num in sorted_option_nums:
            values = options[option_num]
            for value in values:
                delta = option_num - last_option_num
                
                header_byte, delta_bytes = self._encode_field_value(delta)
                length_byte, length_bytes = self._encode_field_value(len(value))

                header_byte = (header_byte * 16) + length_byte

                buffer.append(header_byte)
                buffer.extend(delta_bytes)
                buffer.extend(length_bytes)
                buffer.extend(value)

                last_option_num = option_num

        return bytes(buffer)

    def _read_extended_value(
            self,
            initial_value: int,
            data: bytes,
            cursor: int
        ) -> Tuple[int, int]:  

        if initial_value == 13:
            if cursor >= len(data):
                raise PacketLengthError("Truncated extended option (13)")
            extended_value = data[cursor] + 13
            return extended_value, cursor + 1
        
        if initial_value == 14:
            if cursor + 1 >= len(data):
                raise PacketLengthError("Truncated extended option (14)")
            extended_value = struct.unpack("!H", data[cursor:cursor + 2])[0] + 269
            return extended_value, cursor + 2

        if initial_value == 15:
            raise DeltaEncodingError("Option 15 is reserved for payload marker")

        return initial_value, cursor
    
    def _encode_field_value(self, value: int) -> Tuple[int, bytes]:
        if value < 13:
            return value, b''
        
        elif value < 269:
            return 13, struct.pack("!B", value - 13)
        
        elif value <= 65804:
            return 14, struct.pack("!H", value - 269)

        else:
            raise DeltaEncodingError(f"Option too long to encode: {value}")

    def _encode_byte(self, byte: int) -> Tuple[int, int]:
        return self._encode_delta(byte), self._encode_length(byte)

    @bit_field(shift=4, mask=0x0F)
    def _encode_delta(self, byte: int) -> int: pass

    @bit_field(shift=0, mask=0x0F)
    def _encode_length(self, byte: int) -> int: pass
