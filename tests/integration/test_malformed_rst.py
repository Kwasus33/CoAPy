import socket

from src.utils.constant import COAP_PORT, LOCALHOST
from src.datagram.codec import CoAPCodec, CoAPMessage, CoAPType
from src.utils.logger import logger


def test_malformed_rst():
    logger.info("--- SCENARIO 2: Malformed Bytes -> RST ---")
    server_address = (LOCALHOST, COAP_PORT)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(2.0)

    # Send random bytes (invalid CoAP header)
    malformed_data = b'\xff\xff\xff\xffINVALIDDATA'

    try:
        sock.sendto(malformed_data, server_address)
        response_data, _ = sock.recvfrom(1024)

        # Decode response using codec
        codec = CoAPCodec()
        message: CoAPMessage = codec.decode(response_data)

        logger.info(f"Sent: {malformed_data}")
        logger.info(f"Received bytes: {response_data.hex()}")

        # Get message type from header
        received_type = message.header_info.message_type
        logger.info(f"Message type (from header): {received_type}")

        # Check if it's RST (CoAPType.RST)
        if received_type == CoAPType.RST:
            logger.info("[SUCCESS] Server responded with RST.")
        else:
            logger.error(f"[ERROR] Expected RST, received: {received_type}")

    except socket.timeout:
        logger.error("[ERROR] No response from server (Timeout).")
    except Exception as e:
        logger.error(f"[ERROR] {e}")
    finally:
        sock.close()


if __name__ == "__main__":
    test_malformed_rst()