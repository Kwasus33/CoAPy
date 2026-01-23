import asyncio
from aiocoap import Context, Message, GET, POST, NON, CON

from src.utils.logger import logger


async def test_mixed_flow():
    logger.info("--- SCENARIO: GET(ACK) -> POST(NON) -> GET(ACK) ---")
    protocol = await Context.create_client_context()
    uri = "coap://127.0.0.1:5683/temp"

    logger.info("[1] Sending GET (CON)...")
    req1 = Message(code=GET, mtype=CON, uri=uri)
    resp1 = await protocol.request(req1).response
    logger.info(f"    Received: {resp1.payload.decode('utf-8')}")

    logger.info("[2] Sending POST (NON) with value '50.0C'...")
    req2 = Message(code=POST, mtype=NON, uri=uri, payload=b"50.0C")
    await protocol.request(req2).response

    logger.info("[3] Sending GET (CON) again...")
    req3 = Message(code=GET, mtype=CON, uri=uri)
    resp3 = await protocol.request(req3).response
    logger.info(f"    Received: {resp3.payload.decode('utf-8')}")

    if b"50.0C" in resp3.payload:
        logger.info("[SUCCESS] Value was updated by NON message.")
    else:
        logger.error("[ERROR] Value was not updated.")


if __name__ == "__main__":
    asyncio.run(test_mixed_flow())
