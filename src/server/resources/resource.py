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

    def _respond(self, msg: CoAPMessage, code: int, payload: str = ""):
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
            payload=payload.encode("utf-8"),
        )


@dataclass
class TemperatureResource(Resource):
    path: str = "/temp"

    def __init__(self):
        self.temp: str = "Not defined"

    def handle_get(self, msg: CoAPMessage):
        # 010 00101 -> 2: Success, 5: Content -> 2.05 Content = 69
        return self._respond(msg, 69, payload="Content: " + self.temp)

    def handle_post(self, msg: CoAPMessage):
        # 010 00001 -> 2: Success, 1: Created -> 2.01 Created = 65
        if not msg.payload:
            return self._respond(msg, 128, "Bad Request - Payload required")
        self.temp = msg.payload.decode("utf-8")
        return self._respond(msg, 65, payload="Created")

    def handle_put(self, msg: CoAPMessage):
        # 010 00100 -> 2: Success, 4: Changed -> 2.04 Changed = 68
        self.temp = msg.payload.decode("utf-8")
        return self._respond(msg, 68, "Changed")

    def handle_delete(self, msg: CoAPMessage):
        # 010 00010 -> 2: Success, 2: Deleted -> 2.02 Deleted = 66
        self.temp = None
        return self._respond(msg, 66, "Deleted")
