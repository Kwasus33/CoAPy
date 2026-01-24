from dataclasses import dataclass
import random

from src.datagram.codec import CoAPHeaderInfo, CoAPMessage, CoAPType


@dataclass
class Resource:
    """
    Abstract base class for CoAP resources with CRUD operation handlers.
    """

    path: str

    def handle_get(self, _msg: CoAPMessage) -> CoAPMessage:
        """
        Handles GET request, should be overridden.
        """
        raise NotImplementedError

    def handle_post(self, _msg: CoAPMessage) -> CoAPMessage:
        """
        Handles POST request, should be overridden.
        """
        raise NotImplementedError

    def handle_put(self, _msg: CoAPMessage) -> CoAPMessage:
        """
        Handles PUT request, should be overridden.
        """
        raise NotImplementedError

    def handle_delete(self, _msg: CoAPMessage) -> CoAPMessage:
        """
        Handles DELETE request, should be overridden.
        """
        raise NotImplementedError

    def _respond(self, msg: CoAPMessage, code: int, payload: str = "") -> CoAPMessage:
        """
        Creates CoAP response message, using given code and payload
        """
        is_non_request: bool = msg.header_info.message_type == CoAPType.NON
        response_type: CoAPType = CoAPType.NON if is_non_request else CoAPType.ACK

        message_id = random.randint(0, 65535) if is_non_request else msg.message_id

        header_info = CoAPHeaderInfo(
            version=msg.header_info.version,
            message_type=response_type,
            token_length=msg.header_info.token_length,
        )
        return CoAPMessage(
            header_info=header_info,
            code=code,
            message_id=message_id,
            token=msg.token,
            payload=payload.encode("utf-8"),
        )


@dataclass
class TemperatureResource(Resource):
    """
    Example resource that handles temperature data.
    """

    path: str = "/temp"

    def __init__(self):
        """
        Initializes the temperature resource with default "not defined" value.
        """
        self.temp: str = "Not defined"

    def handle_get(self, msg: CoAPMessage) -> CoAPMessage:
        """
        Return the current temperature value (2.05 Content).
        """
        # 010 00101 -> 2: Success, 5: Content -> 2.05 Content = 69
        current_val = self.temp if self.temp is not None else "Not defined"
        return self._respond(msg, 69, payload="Content: " + current_val)

    def handle_post(self, msg: CoAPMessage) -> CoAPMessage:
        """
        Set the temperature value (2.01 Created).
        """
        # 010 00001 -> 2: Success, 1: Created -> 2.01 Created = 65
        if not msg.payload:
            return self._respond(msg, 128, "Bad Request - Payload required")
        self.temp = msg.payload.decode("utf-8")
        return self._respond(msg, 65, payload="Created")

    def handle_put(self, msg: CoAPMessage) -> CoAPMessage:
        """
        Updates the temperature value (2.04 Changed).
        """
        # 010 00100 -> 2: Success, 4: Changed -> 2.04 Changed = 68
        self.temp = msg.payload.decode("utf-8")
        return self._respond(msg, 68, "Changed")

    def handle_delete(self, msg: CoAPMessage) -> CoAPMessage:
        """
        Deletes the temperature value (2.02 Deleted).
        """
        # 010 00010 -> 2: Success, 2: Deleted -> 2.02 Deleted = 66
        self.temp = "Not defined"
        return self._respond(msg, 66, "Deleted")
