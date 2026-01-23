import asyncio
from aiocoap import Context, Message, GET

from src.utils.logger import logger


async def test_get():
    logger.info("Starting GET test...")

    # 1. Create client context
    protocol = await Context.create_client_context()

    # 2. Build GET request
    # Using 0.0.0.0 to avoid issues on Windows
    uri = 'coap://0.0.0.0:5683/temp'
    request = Message(code=GET, uri=uri)

    try:
        # 3. Send and wait for response
        response = await protocol.request(request).response

        logger.info(f"Response Code: {response.code}")
        logger.info(f"Payload: {response.payload.decode('utf-8')}")

        # 4. Assertions (Result verification)
        # Code 2.05 (Content) in aiocoap is represented as an object,
        # but can be compared as string or check properties.
        if response.code.is_successful():
            logger.info("[SUCCESS] GET request successful!")
        else:
            logger.error(f"[FAILURE] Unexpected code: {response.code}")

    except Exception as e:
        logger.error(f"[ERROR] Request failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_get())