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

HOST = "127.0.0.1"


def run_client() -> None:
    codec = CoAPCodec()

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        print(f"Sending packets to {HOST}:{COAP_PORT}...")

        # text_message: bytes = b"Hello CoAP Server!"
        # sock.sendto(text_message, (HOST, COAP_PORT))
        # print("-> Sent text message")

        # fake_coap_packet: bytes = b"\x40\x01\x12\x34"
        # sock.sendto(fake_coap_packet, (HOST, COAP_PORT))
        # print("-> Sent fake CoAP packet")

        request_method = CoAPMethod.GET
        request_path = "/temp"
        header_info = CoAPHeaderInfo(
            version=1, message_type=CoAPType.CON, token_length=8
        )
        msg = CoAPMessage(
            header_info=header_info,
            code=request_method.value,
            message_id=1,
            token=secrets.token_bytes(8),
            options={11: ["temp".encode("utf-8")]},
            payload=request_path.encode("utf-8"),
        )
        msg = codec.encode(msg)

        sock.sendto(msg, (HOST, COAP_PORT))
        print(f"-> Sent request message: {request_method.name} {request_path}")
        data, _ = sock.recvfrom(BUFFER_SIZE)
        msg: CoAPMessage = codec.decode(data)
        print(f"Server response: {msg}")


if __name__ == "__main__":
    run_client()
