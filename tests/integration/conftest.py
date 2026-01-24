import time
from threading import Thread
from unittest.mock import patch

import pytest

from src.server.server import CoAPServer
from src.utils.logger import logger


@pytest.fixture(scope="session")
def server_instance():
    """Start CoAP server in background thread for all integration tests."""
    logger.info("Starting CoAP server for integration tests...")
    server = CoAPServer(max_workers=2)
    
    # Patch signal registration to avoid issues in pytest
    with patch("signal.signal"):
        thread = Thread(target=server.start, daemon=True)
        thread.start()
        time.sleep(0.5)  # Give server time to bind
    
    logger.info("Server started successfully")
    
    yield server
    
    logger.info("Stopping CoAP server...")
    server.stop()
    thread.join(timeout=2)
    logger.info("Server stopped")
