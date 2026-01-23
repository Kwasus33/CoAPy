import socket
import time

from src.datagram.codec import CoAPMessage, CoAPHeaderInfo, CoAPType, CoAPCodec
from src.utils.constant import LOCALHOST, COAP_PORT
from src.utils.logger import logger


def test_deduplication():
    server_address = (LOCALHOST, COAP_PORT)
    codec = CoAPCodec()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(2.0)

    logger.info(f"Connecting to {server_address}...")

    msg_id = 0x1234
    token = b'\xAA\xBB'

    header = CoAPHeaderInfo(version=1, message_type=CoAPType.CON, token_length=len(token))
    options = {11: [b"temp"]}

    msg = CoAPMessage(
        header_info=header,
        code=1,
        message_id=msg_id,
        token=token,
        options=options
    )

    packet_bytes = codec.encode(msg)

    try:
        logger.info("[Client] Sending CON request (Attempt 1)...")
        sock.sendto(packet_bytes, server_address)

        data, _ = sock.recvfrom(1024)
        response_1 = codec.decode(data)
        logger.info(f"[Client] Received ACK 1: {response_1}")

        logger.info("[Client] Sending DUPLICATE CON request (Attempt 2)...")
        time.sleep(0.5)
        sock.sendto(packet_bytes, server_address)

        data, _ = sock.recvfrom(1024)
        response_2 = codec.decode(data)
        logger.info(f"[Client] Received ACK 2: {response_2}")

        assert response_1.message_id == msg_id
        assert response_2.message_id == msg_id

        assert response_1.payload == response_2.payload

        logger.info("[SUCCESS] Server responded to duplicate request correctly!")
        logger.info("Check server logs. You should see: 'Duplicate CON detected... Resending cached response.'")

    except socket.timeout:
        logger.error("[FAILURE] Socket timed out. Server did not reply.")
    except AssertionError as e:
        logger.error(f"[FAILURE] Responses did not match: {e}")
    except Exception as e:
        logger.error(f"[ERROR] {e}")
    finally:
        sock.close()


if __name__ == "__main__":
    test_deduplication()
