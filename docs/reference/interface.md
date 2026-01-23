# User Interface & Logging

This section describes the **CoAPy Server** from the operator's perspective, focusing on the logging system used for monitoring network traffic.

## 1. User Interface (CLI)

The server is a backend application designed to run in a terminal environment or a headless container. Therefore, the command line serves as the primary point of interaction.

### Interaction Model

- **Start:** The user initiates the server using the `make run` command. This triggers the initialization of the UDP socket and the thread pool workers.
- **Monitoring:** Once active, the server provides a continuous stream of logs to `stdout` allowing observation of incoming requests, internal processes, and response generation.
- **Shutdown:** The server handles system signals. A user can stop the process gracefully by sending a `SIGINT` (`Ctrl+C`).

---

## 2. Logging System

The logging system is implemented using Python’s standard `logging` library with a custom configuration.

### Log Entry Format

Every log entry follows a consistent pattern:
`[TIMESTAMP] [LEVEL] - MESSAGE`

### Log Levels

- **INFO:** Used for general lifecycle events and successful request processing.
- **DEBUG:** Lower level binary details (bit-field values, token extraction etc.).
- **WARNING:** Used for protocol violations by clients (like malformed packets) that do not crash the server but should be addressed.
- **ERROR:** Critical issues, that cannot be ignored.

---

## 3. Log Examples and their Interpretation

### Server Initialization

When the server starts, it prints the configuration of the network environment:

```text
INFO - CoAP Server listening on 127.0.0.1:5683 with 5 workers
```

**Meaning:** The server is ready to receive packets, and the system is ready to handle up to 5 concurrent requests (using the thread pool).

### Standard Request Handling

A successful GET request cycle logs look like this:

```text
INFO - Parsed: <CoAPMsg Type=CON, Code=GET, ID=0x1234, Token=0xAB...> from ('127.0.0.1', 50392)
INFO - Encoded server response: <CoAPMsg Type=ACK, Code=2.05, ID=0x1234...>
```

**Meaning:** The server received a Confirmable GET request, matched the Message ID, and sent back ACK with the requested data.

### Duplicate Detection

The server logs specifically when the deduplication mechanism is triggered:

```text
INFO - Duplicate CON detected ID=4660 from ('127.0.0.1', 50392). Resending cached response.

```

**Meaning:** The client re-sent a request that the server already processed. To avoid rerunning the logic, server sent it directly from cache.

---

## 4. Interface Gallery

The following screenshots illustrate the interface during different operational scenarios.

Complete server's session: startup, request handling, and a graceful shutdown:
![server's lifecycle](../screenshots/servers_lifecycle.png)

Client's side side of the transmission:
![client's lifecycle](../screenshots/clients_get_request.png)

Server's reaction to a malformed packet, resulting in an error log and a Reset response:
![server's reaction to malformed](../screenshots/server_malformed_packet.png)
