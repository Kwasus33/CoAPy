import time
from dataclasses import dataclass
from typing import Tuple, Dict, Optional
from threading import Lock
import socket

from src.datagram.codec import CoAPMessage, CoAPType
from src.utils.constant import ACK_TIMEOUT, ACK_RANDOM_FACTOR, MAX_RETRANSMIT
from src.utils.logger import logger


@dataclass
class RetransmissionEntry:
    encoded_message: bytes
    dest_addr: Tuple[str, int]
    message_id: int
    retries: int = 0
    timeout: float = 2.0
    next_send_timestamp: float = 0.0


class ReliabilityLayer:
    """
    Reliability layer implementing deduplication of incoming messages
    and retransmission of outgoing CON (Confirmable) type messages.
    """

    def __init__(self) -> None:
        self._lock = Lock()
        self._incoming_cache: Dict[Tuple[str, int, int], Tuple[bytes, float]] = {}
        self._outgoing_con: Dict[Tuple[str, int, int], RetransmissionEntry] = {}

    def is_duplicate(self, addr: Tuple[str, int], msg: CoAPMessage) -> Optional[bytes]:
        """
        Checks if CON message was already processed.
        Returns bytes from previous response in case of duplicate, None otherwise.
        """
        if msg.header_info.message_type not in (CoAPType.CON, CoAPType.NON):
            return None

        key = (addr[0], addr[1], msg.message_id)

        with self._lock:
            if key in self._incoming_cache:
                logger.info(
                    f"Duplicate CON detected ID={msg.message_id} from {addr}. Resending cached response."
                )
                return self._incoming_cache[key][0]

        return None

    def cache_response(
        self, addr: Tuple[str, int], request_msg: CoAPMessage, response_bytes: bytes
    ) -> None:
        """
        Remembers response for CON request in order to resend it in case it is a duplicate.
        """
        if request_msg.header_info.message_type in (CoAPType.CON, CoAPType.NON):
            key = (addr[0], addr[1], request_msg.message_id)
            with self._lock:
                self._incoming_cache[key] = (response_bytes, time.time())
                logger.debug(
                    f"Cached response for MSG ID={request_msg.message_id} to {addr}"
                )

    def send_message(
        self,
        sock: socket.socket,
        response_bytes: bytes,
        response_msg: CoAPMessage,
        addr: Tuple[str, int],
    ) -> None:
        """
        Send message through socket. If CON, adds to the retransmission queue.
        """
        try:
            sock.sendto(response_bytes, addr)

            if response_msg.header_info.message_type == CoAPType.CON:
                initial_timeout = ACK_TIMEOUT * ACK_RANDOM_FACTOR

                entry = RetransmissionEntry(
                    encoded_message=response_bytes,
                    dest_addr=addr,
                    message_id=response_msg.message_id,
                    retries=0,
                    timeout=initial_timeout,
                    next_send_timestamp=time.time() + initial_timeout,
                )

                key = (addr[0], addr[1], response_msg.message_id)
                with self._lock:
                    self._outgoing_con[key] = entry
                    logger.debug(
                        f"Added MSG ID={response_msg.message_id} to retransmission queue for {addr}"
                    )

        except OSError as e:
            logger.error(f"Failed to send message to {addr}: {e}")

    def handle_ack(self, addr: Tuple[str, int], msg: CoAPMessage) -> None:
        """
        Deletes message from the retransmission queue upon receiving ACK or RST.
        """
        if msg.header_info.message_type in (CoAPType.ACK, CoAPType.RST):
            key = (addr[0], addr[1], msg.message_id)

            with self._lock:
                if key in self._outgoing_con:
                    del self._outgoing_con[key]
                    logger.info(
                        f"ACK/RST received for MSG ID={msg.message_id} from {addr}. Retransmission stopped."
                    )

    def process_retransmissions(self, sock: socket.socket) -> None:
        """
        Periodically called method in main loop.
        Checks for timeouts and resumes dispatch (Exponential Backoff).
        """
        now = time.time()
        keys_to_remove = []

        with self._lock:
            for key, entry in self._outgoing_con.items():
                if now >= entry.next_send_timestamp:
                    if entry.retries < MAX_RETRANSMIT:
                        logger.info(
                            f"Retransmitting MSG ID={entry.message_id} to {entry.dest_addr} (Retry {entry.retries + 1}/{MAX_RETRANSMIT})"
                        )

                        try:
                            sock.sendto(entry.encoded_message, entry.dest_addr)
                        except OSError as e:
                            logger.error(f"Retransmission failed: {e}")

                        entry.retries += 1
                        entry.timeout *= 2.0
                        entry.next_send_timestamp = now + entry.timeout
                    else:
                        logger.warning(
                            f"Max retransmissions reached for MSG ID={entry.message_id} to {entry.dest_addr}. Dropping."
                        )
                        keys_to_remove.append(key)

            for key in keys_to_remove:
                del self._outgoing_con[key]
