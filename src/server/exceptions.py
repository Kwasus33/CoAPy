class CoAPBaseException(Exception):
    pass

class BitFieldValidationError(CoAPBaseException):
    pass

class PacketLengthError(CoAPBaseException):
    pass

class HeaderTokenError(CoAPBaseException):
    pass

class DeltaEncodingError(CoAPBaseException):
    pass
