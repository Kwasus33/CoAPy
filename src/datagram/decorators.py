import errno
import sys
from functools import wraps
from typing import Callable

from src.utils.exceptions import BitFieldValidationError
from src.utils.logger import logger


def bit_field(
    shift: int,
    mask: int,
    validator: Callable[[int], bool] | None = None,
    error_msg: str = "Bit manipulation validation failed",
) -> Callable:
    """
    Decorator factory for bit field extraction and validation.
    Handles shifting and masking to extract specific bits from a byte.
    Can also validate extracted value using 'validator' function.
    """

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


def trap_socket_errors(func: Callable) -> Callable:
    """
    Wrapper for socket init functions to catch common errors.
    Converts them into user-friendly log messages before exiting the program.
    """

    @wraps(func)
    def wrapper(self, *args, **kwargs):
        try:
            return func(self, *args, **kwargs)
        except PermissionError:
            logger.error(
                f"Permission denied: Cannot bind to port {self._port}. Try using sudo or a port > 1024."
            )
            sys.exit(1)
        except OSError as e:
            if e.errno == errno.EADDRINUSE:
                logger.error(f"Port {self._port} is already in use by another process.")
            else:
                logger.error(f"Failed to start server: {e}")
            sys.exit(1)

    return wrapper
