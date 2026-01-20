from src.utils.constant import BUFFER_SIZE, COAP_PORT
from src.datagram.codec import (
    CoAPCodec,
    CoAPMessage,
    CoAPHeaderInfo,
    CoAPType,
    CoAPMethod,
)

import socket
import secrets
import time

HOST = "127.0.0.1"


def run_client() -> None:
    codec = CoAPCodec()

    temp = -15
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        while True:
            time.sleep(10)
            print(f"Sending packets to {HOST}:{COAP_PORT}...")

            request_method = CoAPMethod.POST
            request_path = "temp"
            header_info = CoAPHeaderInfo(
                version=1, message_type=CoAPType.CON, token_length=8
            )
            msg = CoAPMessage(
                header_info=header_info,
                code=request_method.value,
                message_id=6,
                token=secrets.token_bytes(8),
                options={11: [request_path.encode("utf-8")]},
                payload=f"{temp}°C".encode("utf-8"),
            )
            msg = codec.encode(msg)

            sock.sendto(msg, (HOST, COAP_PORT))
            print(f"-> Sent request message: {request_method.name} {request_path}")
            data, _ = sock.recvfrom(BUFFER_SIZE)
            msg: CoAPMessage = codec.decode(data)
            print(f"Server response: {msg}")

            temp += 1


if __name__ == "__main__":
    run_client()
