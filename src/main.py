from .server.server import CoAPServer
from .server.logger import logger

def main() -> None:
    logger.info("Hello from coap-protocol-implementation!")
    with CoAPServer() as server:
        server.start()

if __name__ == "__main__":
    main()
