from typing import Callable, Optional
from .exceptions import BitFieldValidationError
from functools import wraps


def bit_field(
        shift: int,
        mask: int,
        validator: Optional[Callable[[int], bool]] = None,
        error_msg: str = "Bit manipulation validation failed",
    ) -> Callable:
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(self, byte: int) -> int:
            extracted_value: int
            extracted_value = (byte >> shift) & mask

            if validator and not validator(extracted_value):
                raise BitFieldValidationError(f"{error_msg} | Got {extracted_value}")

            return extracted_value
        return wrapper
    return decorator
