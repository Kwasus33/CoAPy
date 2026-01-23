import asyncio
from aiocoap import Context, Message, GET, POST, NON, CON

from src.utils.logger import logger


async def test_mixed_flow():
    logger.info("--- SCENARIO 3: GET(ACK) -> POST(NON) -> GET(ACK) ---")
    protocol = await Context.create_client_context()
    uri = "coap://127.0.0.1:5683/temp"

    # Step 1: GET (CON) - initial check
    logger.info("[1] Sending GET (CON)...")
    req1 = Message(code=GET, mtype=CON, uri=uri)
    resp1 = await protocol.request(req1).response
    logger.info(f"    Received: {resp1.payload.decode('utf-8')}")

    # Step 2: POST (NON) - state change without acknowledgment
    logger.info("[2] Sending POST (NON) with value '50.0C'...")
    # NON = we don't expect ACK, but server should process it
    req2 = Message(code=POST, mtype=NON, uri=uri, payload=b"50.0C")
    # request(req2).response would wait for a response, which may not be present with NON (or be NON)
    # aiocoap will handle this, but for safety let's give the server time to process
    await protocol.request(req2).response

    # Step 3: GET (CON) - check if state changed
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
