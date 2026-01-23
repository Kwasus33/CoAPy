import asyncio
from aiocoap import Context, Message, DELETE

from src.utils.logger import logger


async def test_delete():
    logger.info("Starting DELETE test...")

    protocol = await Context.create_client_context()

    uri = 'coap://0.0.0.0:5683/temp'

    request = Message(code=DELETE, uri=uri)

    try:
        response = await protocol.request(request).response

        logger.info(f"Response Code: {response.code}")
        logger.info(f"Response Payload: {response.payload.decode('utf-8')}")

        # Expected code 2.02 Deleted
        # Numeric value: (2 << 5) | 2 = 64 | 2 = 66
        if response.code.is_successful() and int(response.code) == 66:
            logger.info("[SUCCESS] DELETE request successful! Resource deleted.")
        else:
            logger.error(f"[FAILURE] Unexpected code: {response.code}")

    except Exception as e:
        logger.error(f"[ERROR] Request failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_delete())
