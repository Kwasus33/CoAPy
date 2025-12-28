from dataclasses import dataclass

@dataclass
class CoAPMessage:
    version: int
    message_type: int
    token_length: int
    code: int
    message_id: int
    payload: bytes = b''


class CoAPCodec:

    @staticmethod
    def decode(data: bytes) -> CoAPMessage:
        return None
    
    
    
