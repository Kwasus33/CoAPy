import logging

from .constant import LOGGER_NAME

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s %(message)s'
)

logger: logging.Logger = logging.getLogger(LOGGER_NAME)
