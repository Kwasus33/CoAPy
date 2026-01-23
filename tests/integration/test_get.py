import asyncio
from aiocoap import Context, Message, GET

from src.utils.logger import logger


async def test_get():
    logger.info("Starting GET test...")

    protocol = await Context.create_client_context()

    uri = 'coap://0.0.0.0:5683/temp'
    request = Message(code=GET, uri=uri)

    try:
        response = await protocol.request(request).response

        logger.info(f"Response Code: {response.code}")
        logger.info(f"Payload: {response.payload.decode('utf-8')}")

        if response.code.is_successful():
            logger.info("[SUCCESS] GET request successful!")
        else:
            logger.error(f"[FAILURE] Unexpected code: {response.code}")

    except Exception as e:
        logger.error(f"[ERROR] Request failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_get())