from typing import Callable
from functools import wraps


def bit_extractor(shift: int, mask: int) -> Callable:
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(self, byte: int) -> int:
            extracted_value: int
            extracted_value = (byte >> shift) & mask
            return extracted_value
        return wrapper
    return decorator
