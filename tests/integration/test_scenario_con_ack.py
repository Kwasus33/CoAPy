import socket

from src.datagram.codec import CoAPCodec, CoAPMessage, CoAPHeaderInfo, CoAPType
from src.utils.constant import COAP_PORT, LOCALHOST
from src.utils.logger import logger

def test_con_ack():
    logger.info("--- SCENARIO: CON -> ACK ---")
    server_address = (LOCALHOST, COAP_PORT)
    codec = CoAPCodec()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(2.0)

    msg_id = 0x1111
    token = b'\x01'
    header = CoAPHeaderInfo(version=1, message_type=CoAPType.CON, token_length=len(token))
    msg = CoAPMessage(header_info=header, code=1, message_id=msg_id, token=token, options={11: [b"temp"]})

    data = codec.encode(msg)

    try:
        sock.sendto(data, server_address)
        response_data, _ = sock.recvfrom(1024)
        response = codec.decode(response_data)

        logger.info(f"Sent: Type=CON (0), ID={msg_id}")
        logger.info(f"Received: {response}")

        if response.header_info.message_type == CoAPType.ACK:
            logger.info("[SUCCESS] Received ACK confirmation.")
        else:
            logger.info(f"[ERROR] Expected ACK, received: {response.header_info.message_type}")

    except Exception as e:
        logger.info(f"[ERROR] {e}")
    finally:
        sock.close()


if __name__ == "__main__":
    test_con_ack()
