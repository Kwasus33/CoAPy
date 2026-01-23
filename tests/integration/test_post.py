import asyncio
from aiocoap import Context, Message, POST

from src.utils.logger import logger


async def test_post():
    logger.info("Starting POST test...")

    protocol = await Context.create_client_context()

    payload = b"24.5C"

    uri = 'coap://0.0.0.0:5683/temp'

    request = Message(code=POST, uri=uri, payload=payload)

    try:
        response = await protocol.request(request).response

        logger.info(f"Response Code: {response.code}")
        logger.info(f"Response Payload: {response.payload.decode('utf-8')}")

        if response.code.is_successful() and int(response.code) == 65:
            logger.info("[SUCCESS] POST request successful! Temperature updated.")
        else:
            logger.error(f"[FAILURE] Unexpected code: {response.code}")

    except Exception as e:
        logger.error(f"[ERROR] Request failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_post())
