import socket
import time

from src.datagram.codec import CoAPCodec, CoAPMessage, CoAPHeaderInfo, CoAPType
from src.utils.constant import COAP_PORT, LOCALHOST
from src.utils.logger import logger


def test_deduplication():
    logger.info("--- SCENARIO 4: Deduplication ---")
    server_address = (LOCALHOST, COAP_PORT)
    codec = CoAPCodec()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(2.0)

    # CON message with unique ID
    msg_id = 0x9999
    token = b'\xAB'
    header = CoAPHeaderInfo(version=1, message_type=CoAPType.CON, token_length=len(token))
    msg = CoAPMessage(header_info=header, code=1, message_id=msg_id, token=token, options={11: [b"sensors", b"temp"]})
    data = codec.encode(msg)

    try:
        # 1. First transmission
        logger.info("[Client] Sending message (Attempt 1)")
        sock.sendto(data, server_address)
        resp1_data, _ = sock.recvfrom(1024)
        resp1 = codec.decode(resp1_data)
        logger.info(f"[Client] Received ACK 1: {resp1}")

        # 2. Second transmission (DUPLICATE - same message_id)
        logger.info("[Client] Sending DUPLICATE (Attempt 2)")
        time.sleep(0.1)
        sock.sendto(data, server_address)

        resp2_data, _ = sock.recvfrom(1024)
        resp2 = codec.decode(resp2_data)
        logger.info(f"[Client] Received ACK 2: {resp2}")

        # Verification
        if resp1.message_id == resp2.message_id == msg_id and resp1.payload == resp2.payload:
            logger.info("[SUCCESS] Server detected duplicate and sent the same response.")
        else:
            logger.error("[ERROR] Responses differ!")

    except Exception as e:
        logger.error(f"[ERROR] {e}")
    finally:
        sock.close()

if __name__ == "__main__":
    test_deduplication()