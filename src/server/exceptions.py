class CoAPBaseException(Exception):
    """
    Base class for all CoAP related exceptions.
    """

    pass


class BitFieldValidationError(CoAPBaseException):
    """
    Raised when bit-field is invalid during header parsing.
    """

    pass


class PacketLengthError(CoAPBaseException):
    """
    Raised when the data stream is too short or invalid.
    Mainly when packet is <4 bytes long or when declared length exceeds actual length.
    """

    pass


class HeaderTokenError(CoAPBaseException):
    """
    Raised when the header's token len is invalid (>8 bytes).
    """

    pass


class DeltaEncodingError(CoAPBaseException):
    """
    Raised when parsing CoAP option delta fails.
    """

    pass
