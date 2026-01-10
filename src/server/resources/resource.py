from src.datagram.codec import CoAPMessage, CoAPHeaderInfo, CoAPType

from dataclasses import dataclass


@dataclass
class Resource:
    path: str

    def handle_get(self, _msg: CoAPMessage) -> CoAPMessage:
        raise NotImplementedError

    def handle_post(self, _msg: CoAPMessage) -> CoAPMessage:
        raise NotImplementedError

    def handle_put(self, _msg: CoAPMessage) -> CoAPMessage:
        raise NotImplementedError

    def handle_delete(self, _msg: CoAPMessage) -> CoAPMessage:
        raise NotImplementedError

    def _respond(self, msg: CoAPMessage, code: int, payload: bytes = b""):
        header_info = CoAPHeaderInfo(
            version=msg.header_info.version,
            message_type=CoAPType.ACK,
            token_length=msg.header_info.token_length,
        )
        return CoAPMessage(
            header_info=header_info,
            code=code,
            message_id=msg.message_id,
            token=msg.token,
            payload=payload,
        )


@dataclass
class TemperatureResource(Resource):
    path: str = "/temp"

    def __init__(self):
        self.temp: str = "21°C"

    def handle_get(self, msg: CoAPMessage):
        # 010 00101 -> 2: Success, 5: Content -> 2.05 -> 69
        return self._respond(msg, 69, payload=self.temp.encode("utf-8"))

    def handle_post(self, msg: CoAPMessage): ...

    def handle_put(self, msg: CoAPMessage): ...

    def handle_delete(self, msg: CoAPMessage):
        self.temp = None
        ...
