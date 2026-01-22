import asyncio
from .server.server import CoAPServer
from .utils.logger import logger


async def run_server() -> None:
    """
    Async helper to handle server execution.
    """
    with CoAPServer() as server:
        await server.start()


def main() -> None:
    """
    Application entry point. Starts the CoAP server.
    """
    logger.info("Hello from coap-protocol-implementation application!")
    try:
        asyncio.run(run_server())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
