import socket
import secrets
import threading
from src.utils.constant import BUFFER_SIZE, COAP_PORT
from src.datagram.codec import (
    CoAPCodec,
    CoAPMessage,
    CoAPHeaderInfo,
    CoAPType,
    CoAPMethod,
)

HOST = "127.0.0.1"
CLIENTS_COUNT = 10


def send_request(cid):
    codec = CoAPCodec()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(2.0)

        msg = CoAPMessage(
            header_info=CoAPHeaderInfo(
                version=1, message_type=CoAPType.CON, token_length=8
            ),
            code=CoAPMethod.GET.value,
            message_id=secrets.randbits(16),
            token=secrets.token_bytes(8),
            options={11: [b"temp"]},
        )

        sock.sendto(codec.encode(msg), (HOST, COAP_PORT))

        try:
            data, _ = sock.recvfrom(BUFFER_SIZE)
            response = codec.decode(data)
            print(f"Client {cid:02d}, Response: {response.code}")
        except Exception as e:
            print(f"Client {cid:02d}, Error: {e}")


def run():
    print(f"Starting test with {CLIENTS_COUNT} clients...")
    threads = []

    for i in range(CLIENTS_COUNT):
        t = threading.Thread(target=send_request, args=(i,))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    print("Test finished.")


if __name__ == "__main__":
    run()
