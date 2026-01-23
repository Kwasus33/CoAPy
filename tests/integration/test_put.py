import asyncio
from aiocoap import Context, Message, PUT

from src.utils.logger import logger


async def test_put():
    logger.info("Starting PUT test...")

    protocol = await Context.create_client_context()

    # New value to overwrite
    payload = b"30.5C"

    uri = 'coap://0.0.0.0:5683/temp'

    request = Message(code=PUT, uri=uri, payload=payload)

    try:
        response = await protocol.request(request).response

        logger.info(f"Response Code: {response.code}")
        logger.info(f"Response Payload: {response.payload.decode('utf-8')}")

        # Expected code 2.04 Changed
        # Numeric value: (2 << 5) | 4 = 64 | 4 = 68
        if response.code.is_successful() and int(response.code) == 68:
            logger.info("[SUCCESS] PUT request successful! Resource changed.")
        else:
            logger.error(f"[FAILURE] Unexpected code: {response.code}")

    except Exception as e:
        logger.error(f"[ERROR] Request failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_put())
