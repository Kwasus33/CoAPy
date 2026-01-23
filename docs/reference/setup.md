# Installation and Setup

This guide will walk you through the process of setting up the **CoAPy Server** environment, running the server, and executing tests.

## Prerequisites

Before you begin, ensure you have the following installed on your system:

- **Python 3.12+** (if running locally)
- **uv** (recommended Python package manager)
- **Docker & Docker Compose** (for containerized execution)
- **Make** (for automated command execution)

---

## Quick Start

### A. Using Docker

Running the server in a container

1. **add temporary PYTHONPATH of your local project in terminal session**:

```bash
  export PYTHONPATH="{project-local-dir}/coap-protocol-implementation:$PYTHONPATH"
```

2.**Build docker image and run the server in the background**:

```bash
  make docker-build
  make docker-run
```

3. **Access to server's logs**:

```bash
  docker logs -f coapy-server_inst
```

### B. Local Execution

If you prefer to run the server directly on your host machine:

1. **Install dependencies:**

```bash
uv sync
```

2. **Launch the server:**

```bash
make run
```

---

## Testing and Verification

To ensure the server is operating correctly, you can run the automated test suite or use the provided manual test clients.

### Automated Tests

The project uses `pytest` for unit and integration testing.

```bash
make test
```

### Manual Integration Clients

You can trigger a sequence of CoAP requests (GET, POST, PUT, DELETE) to verify resource handling:

```bash
make run-client
```

To run multi-threaded stress test to test server's concurrency handling and stability use:

```bash
make stress-test
```
