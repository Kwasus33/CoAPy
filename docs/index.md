# Project: CoAP Server Implementation (RFC 7252) -> **CoAPy Server**

### Main Objective

The goal of this project is to implement a CoAP (Constrained Application Protocol) server from scratch, without utilizing any dedicated protocol libraries. The server supports REST-style communication using the following methods:

- **GET** - Resource retrieval,
- **POST** - Creation or processing,
- **PUT** - Update,
- **DELETE** - Deletion.

The project focuses on engineering quality, modularity, and strict compliance with the **RFC 7252** standard.

### Bibliography

- **RFC 7252**: The Constrained Application Protocol - [https://datatracker.ietf.org/doc/html/rfc7252](https://datatracker.ietf.org/doc/html/rfc7252)
- **Wikipedia**: [https://en.wikipedia.org/wiki/Constrained_Application_Protocol](https://en.wikipedia.org/wiki/Constrained_Application_Protocol)

### Project Assumptions

#### Functional

- **Transport:** Communication via UDP protocol on port 5683.
- **Message Model:** Support for _Confirmable_ (CON), _Non-confirmable_ (NON), _Acknowledgement_ (ACK), and _Reset_ (RST) message types.
- **Binary Format:** Manual parsing and build of CoAP headers (Version, Type, Token, Code, Message ID) and Options.
- **Routing:** Path mapping (`Uri-Path`) to objects of classes inheriting from a base `Resource` class.
- **Content-Format:** Support for `text/plain` and `application/json`.

#### Non-functional (Code Quality & Environment)

- **Language & Standards:** Python 3.12 with full utilization of **Type Hints** (PEP 484) and **Object-Oriented Design** (SOLID).
- **No Protocol Dependencies:** Protocol logic implemented exclusively using the Python standard library (`socket`, `struct`, `enum`).
- **Management:** Automation via `make` and containerization using `Docker` / `Docker Compose`.
- **Logging:** Structured logs to `stdout` (levels: INFO, DEBUG, ERROR).
- **Signal Handling:** Graceful shutdown upon receiving `SIGINT` or `SIGTERM` signals.

### Basic Use Cases

**Temperature Reading (GET):**

- Client sends `GET /sensors/temp` (CON).
- Server parses the bytes and routes the request to a specific handler, e.g., `TemperatureResource`.
- Server returns `2.05 Content` (ACK) with a payload like `21.5C`.

**Device State Change (PUT):**

- Client sends `PUT /actuators/led` with payload `{"status": "on"}`.
- Server updates its state and returns `2.04 Changed`.

**Error Handling (4.04):**

- Client requests a nonexistent resource `/unknown`.
- Router finds no match and returns `4.04 Not Found`.

**Reliability (Retransmission):**

- Server sends a CON response.
- No ACK from the client -> Server retransmits the message after a random interval (according to RFC 7252).

### Potential Error Analysis

**Malformed Packet:**

- _Scenario:_ Version mismatch (not 1) or header too short.
- _Handling:_ Silent drop or RST response. Log as `WARNING`.

**Options Parsing Error:**

- _Scenario:_ Invalid Delta Encoding format.
- _Handling:_ Return `4.00 Bad Request`.

**Port 5683 Busy:**

- _Scenario:_ Conflict with another process.
- _Handling:_ Raise a critical exception on start, log the error, and `exit(1)`.

**Resource Logic Exception:**

- _Scenario:_ Unexpected error in the handler code (e.g., `ValueError`).
- _Handling:_ Catch-all in the router, returning `5.00 Internal Server Error`.

### Technical Stack

- **OS:** Linux (Ubuntu).
- **Python:** 3.12 (latest stable).
- **Package Management:** `uv` (environment), `Makefile` (automation).
- **Containerization:** Docker + Docker Compose.
- **CI/CD & Quality:** GitLab CI with Linting/Type Checking (`ruff`/`mypy`).
- **Testing:** `pytest` (unit tests), `aiocoap` (client for integration tests).
- **Tools:** Wireshark, VS Code.

### Solution Architecture

The system is divided into layers following the object-oriented paradigm. The diagram below illustrates the flow of data between modules:

![CoAP architecture diagram](CoAP-architecture-eng.svg)

For more complex architecture design description and explanation visit [**Architecture & Logic**](reference/architecture.md) page.

**Module Description:**

1. **UDP Server:** Handles socket operations and signal management.
2. **Codec (Serializer/Deserializer):** Responsible for converting between `bytes` and `CoAPMessage` using the `struct` module.
3. **Reliability Layer:** Manages Acknowledgements (ACK) and Message ID deduplication.
4. **Router:** A tree based structure mapping URI paths to Resource class instances.
5. **Resources:** Classes inheriting from an abstract base class, implementing `handle_get`, `handle_put`, etc.

### Testing Methodology

1. **Unit Testing:** Verifying the Codec (bits corectness) and Router (path mapping).
2. **Integration Testing:** Containerized server vs. a test script using the `aiocoap` library.
3. **Manual Testing:** Log verification and packet inspection via Wireshark.
