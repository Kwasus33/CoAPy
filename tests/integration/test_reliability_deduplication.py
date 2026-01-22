import socket
import time
import sys
import os

from src.datagram.codec import CoAPMessage, CoAPHeaderInfo, CoAPType, CoAPCodec
from src.utils.constant import LOCALHOST, COAP_PORT


sys.path.append(os.getcwd())


def test_deduplication():
    server_address = (LOCALHOST, COAP_PORT)
    codec = CoAPCodec()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(2.0)

    print(f"Connecting to {server_address}...")

    msg_id = 0x1234
    token = b'\xAA\xBB'

    header = CoAPHeaderInfo(version=1, message_type=CoAPType.CON, token_length=len(token))
    options = {11: [b"sensors", b"temp"]}

    msg = CoAPMessage(
        header_info=header,
        code=1,
        message_id=msg_id,
        token=token,
        options=options
    )

    packet_bytes = codec.encode(msg)

    try:
        print("\n[Client] Sending CON request (Attempt 1)...")
        sock.sendto(packet_bytes, server_address)

        data, _ = sock.recvfrom(1024)
        response_1 = codec.decode(data)
        print(f"[Client] Received ACK 1: {response_1}")

        print("\n[Client] Sending DUPLICATE CON request (Attempt 2)...")
        time.sleep(0.5)
        sock.sendto(packet_bytes, server_address)

        data, _ = sock.recvfrom(1024)
        response_2 = codec.decode(data)
        print(f"[Client] Received ACK 2: {response_2}")

        assert response_1.message_id == msg_id
        assert response_2.message_id == msg_id

        assert response_1.payload == response_2.payload

        print("\n[SUCCESS] Server responded to duplicate request correctly!")
        print("Check server logs. You should see: 'Duplicate CON detected... Resending cached response.'")

    except socket.timeout:
        print("\n[FAILURE] Socket timed out. Server did not reply.")
    except AssertionError as e:
        print(f"\n[FAILURE] Responses did not match: {e}")
    except Exception as e:
        print(f"\n[ERROR] {e}")
    finally:
        sock.close()


if __name__ == "__main__":
    test_deduplication()
